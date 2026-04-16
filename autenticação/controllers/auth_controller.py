from datetime import datetime
from flask import Blueprint, render_template, request, redirect, session, flash
from werkzeug.security import check_password_hash, generate_password_hash
from models.usuario_model import (
    buscar_usuario,
    atualizar_tentativas,
    desativar_usuario,
    atualizar_login,
    atualizar_senha
)
from functools import wraps

auth = Blueprint('auth', __name__)

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'usuario' not in session:
            flash("Você precisa estar logado para acessar esta página")
            return redirect('/login')
        return f(*args, **kwargs)
    return decorated_function

@auth.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        senha = request.form['senha']

        user = buscar_usuario(email)

        if not user:
            flash("❌ Usuário ou senha inválidos")
            return redirect('/login')

        if not user['ativo']:
            flash("⚠️ Usuário bloqueado")
            return redirect('/login')

        current_hour = datetime.now().hour
        if current_hour < 8 or current_hour >= 18:
            flash("⚠️ Acesso permitido apenas entre 08h e 18h")
            return redirect('/login')

        if not check_password_hash(user['senha'], senha):
            tentativas = user['tentativas_login'] + 1
            atualizar_tentativas(email, tentativas)

            if tentativas >= 3:
                desativar_usuario(email)
                flash("⚠️ Usuário bloqueado após 3 tentativas")
            else:
                flash("❌ Usuário ou senha inválidos")

            return redirect('/login')

        session['usuario'] = user['email']

        if user['ultimo_login'] is None:
            flash("Primeiro acesso: por favor, altere a senha")
            return redirect('/primeiro-acesso')

        atualizar_login(email)
        flash("✅ Login realizado com sucesso")
        return redirect('/dashboard')

    return render_template('login.html')

@auth.route('/primeiro-acesso', methods=['GET', 'POST'])
@login_required
def primeiro_acesso():
    if request.method == 'POST':
        nova_senha = request.form['nova_senha']
        senha_hash = generate_password_hash(nova_senha)

        atualizar_senha(session['usuario'], senha_hash)

        flash("✅ Senha atualizada com sucesso")
        return redirect('/dashboard')

    return render_template('primeiro_acesso.html')

@auth.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html', usuario=session.get('usuario'))

@auth.route('/logout')
def logout():
    session.clear()
    flash("👋 Logout realizado com sucesso")
    return redirect('/login')