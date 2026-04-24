from flask import Flask, jsonify, request
from flask_cors import CORS
import jwt
import json
from datetime import datetime, timedelta
from pathlib import Path

app = Flask(__name__)
CORS(app)

# ⚠️ MUDE ESTA CHAVE SECRETA!
app.config['SECRET_KEY'] = 'insane-bot-2026-gustaiwnl-secret'

# Caminho para o banco de dados
DATABASE_PATH = Path(__file__).parent.parent.parent / "database"

# ========================================
# USUÁRIOS DO DASHBOARD
# ========================================
USERS = {
    "admin": "admin123",           # ⚠️ MUDE A SENHA!
    "gustaiwnl": "minhasenha123"   # ⚠️ MUDE A SENHA!
}

# ========================================
# LOGIN
# ========================================
@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    
    if username in USERS and USERS[username] == password:
        token = jwt.encode({
            'user': username,
            'exp': datetime.utcnow() + timedelta(hours=24)
        }, app.config['SECRET_KEY'])
        
        return jsonify({
            'success': True,
            'token': token,
            'username': username
        })
    
    return jsonify({
        'success': False,
        'message': 'Usuário ou senha incorretos'
    }), 401

def verify_token(token):
    try:
        data = jwt.decode(token, app.config['SECRET_KEY'], algorithms=["HS256"])
        return data
    except:
        return None

# ========================================
# ESTATÍSTICAS GERAIS
# ========================================
@app.route('/api/stats', methods=['GET'])
def get_stats():
    token = request.headers.get('Authorization')
    if not verify_token(token):
        return jsonify({'error': 'Token inválido'}), 401
    
    total_vips = 0
    ativos = 0
    expirados = 0
    vitalicio = 0
    total_servidores = 0
    
    try:
        if DATABASE_PATH.exists():
            for guild_file in DATABASE_PATH.glob("*.json"):
                total_servidores += 1
                try:
                    with open(guild_file, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        usuarios = data.get("usuarios", {})
                        
                        total_vips += len(usuarios)
                        agora = datetime.now().timestamp()
                        
                        for user_data in usuarios.values():
                            if user_data.get("vitalicio", False):
                                vitalicio += 1
                                ativos += 1
                            elif user_data.get("expira_timestamp", 0) > agora:
                                ativos += 1
                            else:
                                expirados += 1
                except Exception as e:
                    print(f"Erro ao ler {guild_file}: {e}")
                    continue
    except Exception as e:
        print(f"Erro geral: {e}")
    
    return jsonify({
        'total_vips': total_vips,
        'ativos': ativos,
        'expirados': expirados,
        'vitalicio': vitalicio,
        'temporario': total_vips - vitalicio,
        'total_servidores': total_servidores
    })

# ========================================
# LISTAR TODOS OS VIPS
# ========================================
@app.route('/api/vips', methods=['GET'])
def get_vips():
    token = request.headers.get('Authorization')
    if not verify_token(token):
        return jsonify({'error': 'Token inválido'}), 401
    
    all_vips = []
    
    try:
        if DATABASE_PATH.exists():
            for guild_file in DATABASE_PATH.glob("*.json"):
                try:
                    guild_id = guild_file.stem
                    with open(guild_file, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        usuarios = data.get("usuarios", {})
                        
                        agora = datetime.now().timestamp()
                        
                        for user_id, user_data in usuarios.items():
                            is_vitalicio = user_data.get('vitalicio', False)
                            expira_timestamp = user_data.get('expira_timestamp', 0)
                            
                            if is_vitalicio:
                                status = 'ativo'
                                dias_restantes = '∞'
                                expira_em = '♾️ Vitalício'
                            elif expira_timestamp > agora:
                                status = 'ativo'
                                dias_restantes = int((expira_timestamp - agora) / 86400)
                                expira_em = user_data.get('expira_em', 'Desconhecido')
                            else:
                                status = 'expirado'
                                dias_restantes = 0
                                expira_em = user_data.get('expira_em', 'Expirado')
                            
                            vip_info = {
                                'user_id': user_id,
                                'guild_id': guild_id,
                                'cargo': user_data.get('cargo', 'Desconhecido'),
                                'vitalicio': is_vitalicio,
                                'adicionado_em': user_data.get('adicionado_em', 'Desconhecido'),
                                'expira_em': expira_em,
                                'dias_restantes': dias_restantes,
                                'status': status
                            }
                            
                            all_vips.append(vip_info)
                except Exception as e:
                    print(f"Erro ao processar {guild_file}: {e}")
                    continue
    except Exception as e:
        print(f"Erro geral: {e}")
    
    # Ordena por status (ativos primeiro) e depois por dias restantes
    all_vips.sort(key=lambda x: (
        0 if x['status'] == 'ativo' else 1,
        -1 if x['dias_restantes'] == '∞' else -x['dias_restantes'] if isinstance(x['dias_restantes'], int) else 0
    ))
    
    return jsonify({'vips': all_vips, 'total': len(all_vips)})

# ========================================
# BUSCAR VIP ESPECÍFICO
# ========================================
@app.route('/api/vips/<user_id>', methods=['GET'])
def get_vip(user_id):
    token = request.headers.get('Authorization')
    if not verify_token(token):
        return jsonify({'error': 'Token inválido'}), 401
    
    try:
        if DATABASE_PATH.exists():
            for guild_file in DATABASE_PATH.glob("*.json"):
                try:
                    with open(guild_file, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        usuarios = data.get("usuarios", {})
                        
                        if user_id in usuarios:
                            user_data = usuarios[user_id]
                            agora = datetime.now().timestamp()
                            
                            return jsonify({
                                'found': True,
                                'user_id': user_id,
                                'guild_id': guild_file.stem,
                                'data': user_data,
                                'status': 'ativo' if (user_data.get('vitalicio') or user_data.get('expira_timestamp', 0) > agora) else 'expirado'
                            })
                except:
                    continue
    except:
        pass
    
    return jsonify({'found': False, 'message': 'VIP não encontrado'}), 404

# ========================================
# HEALTH CHECK
# ========================================
@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({
        'status': 'online',
        'message': 'INSANE Bot Dashboard API',
        'version': '1.0.0'
    })

# ========================================
# INICIAR SERVIDOR
# ========================================
if __name__ == '__main__':
    print("🚀 INSANE Dashboard API iniciando...")
    print(f"📂 Database path: {DATABASE_PATH}")
    print(f"✅ Servidor rodando em: http://0.0.0.0:5000")
    app.run(host='0.0.0.0', port=5000, debug=True)
