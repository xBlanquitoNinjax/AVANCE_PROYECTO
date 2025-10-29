import os
import sys
sys.path.append('/app')

from flask import Flask, redirect, url_for, render_template, flash
from flask_login import LoginManager, current_user, logout_user
from shared.models import db, User, Device

app = Flask(__name__, 
           template_folder='/app/templates',
           static_folder='/app/static')

app.config['SECRET_KEY'] = 'clave-secreta-admin'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:////app/instance/project.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'admin_login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ✅ IMPORTAR Y REGISTRAR EL BLUEPRINT ANTES DE LAS RUTAS
try:
    from admin_routes import admin_bp
    app.register_blueprint(admin_bp, url_prefix='/admin')
    print("✅ Blueprint de admin registrado correctamente")
except ImportError as e:
    print(f"❌ Error importando admin_routes: {e}")

@app.route('/login', methods=['GET', 'POST'])
def admin_login():
    from shared.forms import LoginForm
    from flask_login import login_user
    from flask import request
    
    if current_user.is_authenticated and current_user.role == 'admin':
        return redirect(url_for('admin.dashboard'))
    
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        
        if user and user.check_password(form.password.data) and user.is_active and user.role == 'admin':
            login_user(user)
            flash('¡Inicio de sesión exitoso como Administrador!', 'success')
            return redirect(url_for('admin.dashboard'))
        else:
            flash('Credenciales incorrectas o no tiene permisos de administrador', 'danger')
    
    return render_template('admin/login.html', form=form)

@app.route('/logout')
def admin_logout():
    logout_user()
    flash('Has cerrado sesión de administrador', 'info')
    return redirect(url_for('admin_login'))

@app.route('/')
def index():
    if current_user.is_authenticated and current_user.role == 'admin':
        return redirect(url_for('admin.dashboard'))
    return redirect(url_for('admin_login'))

def initialize_database():
    with app.app_context():
        try:
            db.create_all()
            
            # Verificar si la tabla users tiene la columna created_by
            from sqlalchemy import inspect
            inspector = inspect(db.engine)
            columns = [col['name'] for col in inspector.get_columns('users')]
            
            if 'created_by' not in columns:
                print("⚠️  La base de datos necesita ser recreada. Elimina instance/project.db y reinicia.")
                return
            
            if not User.query.filter_by(username='admin').first():
                admin = User(
                    username='admin',
                    email='admin@system.com',
                    role='admin'
                    # created_by es NULL por defecto para el admin principal
                )
                admin.set_password('admin123')
                db.session.add(admin)
                print("✅ Admin principal creado: usuario='admin', contraseña='admin123'")
            
            from shared.models import Device
            if Device.query.count() == 0:
                for i in range(1, 21):
                    device = Device(device_code=f"DEVICE_{i:03d}")
                    db.session.add(device)
                print("✅ 20 dispositivos creados")
            
            db.session.commit()
            print("✅ Base de datos inicializada correctamente")
            
        except Exception as e:
            print(f"❌ Error inicializando base de datos: {e}")
            print("💡 Solución: Ejecuta 'docker-compose down -v' y luego 'docker-compose up --build'")

if __name__ == '__main__':
    initialize_database()
    app.run(debug=True, host='0.0.0.0', port=5000)