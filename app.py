import os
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
    
    # Relación inversa: Un representante puede tener varios estudiantes (hermanos)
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
    
    # Clave foránea para conectar con el Representante
    representante_id = db.Column(db.Integer, db.ForeignKey('representante.id'), nullable=True)

# Crear las tablas automáticamente si no existen
with app.app_context():
    db.create_all()

# ==========================================
# RUTAS DEL MÓDULO 2 (Importación y Perfil)
# ==========================================

@app.route('/')
def index():
    estudiantes = Estudiante.query.all()
    return render_template('index.html', estudiantes=estudiantes)

# 1. Ruta para importar estudiantes desde Excel
@app.route('/importar', methods=['GET', 'POST'])
def importar_excel():
    if request.method == 'POST':
        if 'archivo_excel' not in request.files:
            flash('No se seleccionó ningún archivo', 'danger')
            return redirect(request.url)
            
        archivo = request.files['archivo_excel']
        
        if archivo.filename == '':
            flash('Archivo no válido', 'danger')
            return redirect(request.url)
            
        if archivo and archivo.filename.endswith('.xlsx'):
            try:
                df = pd.read_excel(archivo)
                
                importados = 0
                for index, row in df.iterrows():
                    cedula_est = str(row['Cedula']).strip()
                    
                    # Verificar si el estudiante ya existe para no duplicarlo
                    existe = Estudiante.query.filter_by(cedula=cedula_est).first()
                    if not existe:
                        nuevo_est = Estudiante(
                            cedula=cedula_est,
                            nombre=str(row['Nombre']).strip(),
                            apellido=str(row['Apellido']).strip(),
                            ano_curso=str(row['Ano']).strip() if 'Ano' in row else '',
                            seccion=str(row['Seccion']).strip() if 'Seccion' in row else '',
                            direccion=str(row['Direccion']).strip() if 'Direccion' in row else '',
                            telefono=str(row['Telefono']).strip() if 'Telefono' in row else ''
                        )
                        db.session.add(nuevo_est)
                        importados += 1
                
                db.session.commit()
                flash(f'¡Se importaron {importados} estudiantes exitosamente desde el Excel!', 'success')
                return redirect(url_for('index'))
                
            except Exception as e:
                flash(f'Error al procesar el archivo Excel: {str(e)}', 'danger')
                return redirect(request.url)
                
    return render_template('importar.html')

# 2. Perfil del estudiante y gestión de su representante
@app.route('/estudiante/<int:id>', methods=['GET', 'POST'])
def perfil_estudiante(id):
    estudiante = Estudiante.query.get_or_404(id)
    representantes_disponibles = Representante.query.all()
    
    if request.method == 'POST':
        accion = request.form.get('accion')
        
        # Opción A: Vincular un representante existente mediante un selector
        if accion == 'vincular_existente':
            rep_id = request.form.get('representante_id')
            estudiante.representante_id = rep_id
            db.session.commit()
            flash('Representante vinculado correctamente.', 'success')
            
        # Opción B: Crear un representante nuevo manualmente o buscar si ya existe por cédula
        elif accion == 'crear_nuevo':
            cedula_rep = request.form.get('cedula').strip()
            
            # Verificamos si el representante ya fue registrado antes con otro alumno
            representante_existente = Representante.query.filter_by(cedula=cedula_rep).first()
            
            if representante_existente:
                # Si ya existe, simplemente lo asociamos
                estudiante.representante_id = representante_existente.id
                flash('El representante ya estaba registrado en el sistema. Se ha vinculado automáticamente.', 'info')
            else:
                # Si no existe, lo creamos de cero
                nuevo_rep = Representante(
                    cedula=cedula_rep,
                    nombre=request.form.get('nombre').strip(),
                    apellido=request.form.get('apellido').strip(),
                    telefono=request.form.get('telefono').strip(),
                    direccion=request.form.get('direccion').strip(),
                    correo=request.form.get('correo').strip()
                )
                db.session.add(nuevo_rep)
                db.session.commit()
                
                # Vinculamos al estudiante con este nuevo representante creado
                estudiante.representante_id = nuevo_rep.id
                flash('Nuevo representante registrado y vinculado exitosamente.', 'success')
                
            db.session.commit()
            
        return redirect(url_for('perfil_estudiante', id=estudiante.id))
        
    return render_template('perfil.html', estudiante=estudiante, representantes=representantes_disponibles)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)