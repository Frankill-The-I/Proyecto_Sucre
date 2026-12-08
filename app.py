from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
import pandas as pd

app = Flask(__name__)
app.config['SECRET_KEY'] = 'clave_secreta_institucion'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///colegio.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ==========================================
# MODELOS DE BASE DE DATOS
# ==========================================
class Representante(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    cedula = db.Column(db.String(20), unique=True, nullable=False)
    nombre = db.Column(db.String(50), nullable=False)
    apellido = db.Column(db.String(50), nullable=False)
    telefono = db.Column(db.String(20))
    direccion = db.Column(db.String(200))
    correo = db.Column(db.String(100))
    estudiantes = db.relationship('Estudiante', backref='representante', lazy=True)

class Estudiante(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    cedula = db.Column(db.String(20), unique=True, nullable=False)
    nombre = db.Column(db.String(50), nullable=False)
    apellido = db.Column(db.String(50), nullable=False)
    fecha_nacimiento = db.Column(db.String(20))
    ano_curso = db.Column(db.String(20))
    seccion = db.Column(db.String(10))
    direccion = db.Column(db.String(200))
    telefono = db.Column(db.String(20))
    representante_id = db.Column(db.Integer, db.ForeignKey('representante.id'), nullable=True)

with app.app_context():
    db.create_all()

# ==========================================
# RUTAS
# ==========================================

# Página de inicio institucional
@app.route('/')
def inicio():
    return render_template('inicio.html', institucion="U.E.N. Antonio José de Sucre")

# Módulo de Estudiantes (dividido por Año y Sección)
@app.route('/estudiantes')
def listar_estudiantes():
    ano_filtro = request.args.get('ano', '').strip()
    seccion_filtro = request.args.get('seccion', '').strip()

    query = Estudiante.query
    if ano_filtro:
        query = query.filter(Estudiante.ano_curso == ano_filtro)
    if seccion_filtro:
        query = query.filter(Estudiante.seccion == seccion_filtro)

    estudiantes = query.order_by(Estudiante.ano_curso, Estudiante.seccion, Estudiante.apellido).all()

    # Agrupar por (Año, Sección) para mostrarlos divididos claramente
    grupos = {}
    for est in estudiantes:
        clave = (est.ano_curso or "Sin Año", est.seccion or "Sin Sección")
        grupos.setdefault(clave, []).append(est)

    return render_template(
        'estudiantes.html',
        grupos=grupos,
        ano_filtro=ano_filtro,
        seccion_filtro=seccion_filtro
    )

# Importación masiva desde Excel por Año y Sección
@app.route('/importar', methods=['GET', 'POST'])
def importar_excel():
    if request.method == 'POST':
        ano_seleccionado = request.form.get('ano', '').strip()
        seccion_seleccionada = request.form.get('seccion', '').strip()
        sobreescribir_grupo = request.form.get('forzar_grupo') == 'on'

        if 'archivo_excel' not in request.files:
            flash('No se seleccionó ningún archivo.', 'danger')
            return redirect(request.url)

        archivo = request.files['archivo_excel']
        if archivo.filename == '':
            flash('Archivo no válido.', 'danger')
            return redirect(request.url)

        if archivo and archivo.filename.endswith('.xlsx'):
            try:
                df = pd.read_excel(archivo)
                importados = 0
                omitidos = 0

                for _, row in df.iterrows():
                    cedula_est = str(row.get('Cedula', '')).strip()
                    nombre_est = str(row.get('Nombre', '')).strip()
                    apellido_est = str(row.get('Apellido', '')).strip()

                    if not cedula_est or cedula_est.lower() == 'nan' or not nombre_est or not apellido_est:
                        continue

                    existe = Estudiante.query.filter_by(cedula=cedula_est).first()
                    if existe:
                        omitidos += 1
                        continue

                    ano_excel = str(row.get('Ano', '')).strip() if 'Ano' in df.columns and pd.notna(row.get('Ano')) else ''
                    seccion_excel = str(row.get('Seccion', '')).strip() if 'Seccion' in df.columns and pd.notna(row.get('Seccion')) else ''

                    ano_final = ano_seleccionado if (sobreescribir_grupo or not ano_excel) else ano_excel
                    seccion_final = seccion_seleccionada if (sobreescribir_grupo or not seccion_excel) else seccion_excel

                    nuevo_est = Estudiante(
                        cedula=cedula_est,
                        nombre=nombre_est,
                        apellido=apellido_est,
                        ano_curso=ano_final,
                        seccion=seccion_final,
                        direccion=str(row.get('Direccion', '')).strip() if 'Direccion' in df.columns and pd.notna(row.get('Direccion')) else '',
                        telefono=str(row.get('Telefono', '')).strip() if 'Telefono' in df.columns and pd.notna(row.get('Telefono')) else ''
                    )
                    db.session.add(nuevo_est)
                    importados += 1

                db.session.commit()
                flash(
                    f'Importación completada: {importados} estudiantes agregados'
                    f'{f" ({ano_seleccionado} - Sección {seccion_seleccionada})" if ano_seleccionado or seccion_seleccionada else ""}. '
                    f'Omitidos por cédula duplicada: {omitidos}.',
                    'success'
                )
                return redirect(url_for('listar_estudiantes'))

            except Exception as e:
                flash(f'Error al procesar el archivo Excel: {str(e)}', 'danger')
                return redirect(request.url)
        else:
            flash('Por favor sube un archivo con extensión .xlsx.', 'warning')
            return redirect(request.url)

    return render_template('importar.html')

# Perfil del estudiante y gestión de su representante
@app.route('/estudiante/<int:id>', methods=['GET', 'POST'])
def perfil_estudiante(id):
    estudiante = Estudiante.query.get_or_404(id)
    representantes_disponibles = Representante.query.all()

    if request.method == 'POST':
        accion = request.form.get('accion')

        if accion == 'crear_nuevo':
            cedula_rep = request.form.get('cedula', '').strip()
            representante_existente = Representante.query.filter_by(cedula=cedula_rep).first()

            if representante_existente:
                estudiante.representante_id = representante_existente.id
                flash('El representante ya existía en el sistema; se vinculó automáticamente.', 'info')
            else:
                nuevo_rep = Representante(
                    cedula=cedula_rep,
                    nombre=request.form.get('nombre', '').strip(),
                    apellido=request.form.get('apellido', '').strip(),
                    telefono=request.form.get('telefono', '').strip(),
                    direccion=request.form.get('direccion', '').strip(),
                    correo=request.form.get('correo', '').strip()
                )
                db.session.add(nuevo_rep)
                db.session.commit()
                estudiante.representante_id = nuevo_rep.id
                flash('Representante creado y vinculado con éxito.', 'success')

            db.session.commit()

        return redirect(url_for('perfil_estudiante', id=estudiante.id))

    return render_template('perfil.html', estudiante=estudiante, representantes=representantes_disponibles)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)