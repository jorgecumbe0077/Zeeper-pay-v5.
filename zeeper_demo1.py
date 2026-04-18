import os, base64, json, time, urllib3, requests, threading
from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_v1_5
from datetime import datetime
from flask import Flask, render_template_string, request, jsonify

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
app = Flask(__name__)
# Nome do ficheiro único para evitar conflitos com versões anteriores
LEDGER_FILE = "zeeper_v5_final.json"

PRODUTOS = [
    {"id": 1, "nome": "Licença Zeeper OS", "preco": 500.0},
    {"id": 2, "nome": "Router 4G Zeeper", "preco": 1200.0},
    {"id": 3, "nome": "Kit Energia Solar", "preco": 2500.0}
]

def init_ledger():
    """Garante que o ficheiro existe com estrutura correta"""
    if not os.path.exists(LEDGER_FILE):
        with open(LEDGER_FILE, "w") as f:
            json.dump({"txs": []}, f)

def save_tx(tx):
    init_ledger()
    with open(LEDGER_FILE, "r+") as f:
        data = json.load(f)
        data["txs"].append(tx)
        f.seek(0)
        json.dump(data, f, indent=4)
        f.truncate()

def simulate_webhook(cid):
    time.sleep(4)
    if os.path.exists(LEDGER_FILE):
        with open(LEDGER_FILE, "r+") as f:
            data = json.load(f)
            for tx in data['txs']:
                if tx['id'] == cid: tx['status'] = "CONFIRMED"
            f.seek(0)
            json.dump(data, f, indent=4)
            f.truncate()

HTML_V5_FIXED = """
<!DOCTYPE html>
<html lang="pt">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Zeeper Pay v5 Universal</title>
    <style>
        :root { --bg: #010409; --card: #0d1117; --text: #c9d1d9; --accent: #58a6ff; --success: #238636; }
        body { background: var(--bg); color: var(--text); font-family: sans-serif; padding: 20px; }
        .container { max-width: 450px; margin: auto; }
        .product-card { background: var(--card); border: 1px solid #30363d; border-radius: 12px; padding: 15px; margin-bottom: 10px; display: flex; justify-content: space-between; align-items: center; }
        .buy-btn { background: var(--success); color: white; border: none; padding: 10px; border-radius: 6px; cursor: pointer; font-weight: bold; }
        .modal { background: var(--card); border: 1px solid var(--accent); border-radius: 12px; padding: 20px; display: none; margin-top: 15px; }
        select, input { width: 100%; padding: 12px; margin: 8px 0; background: #010409; color: white; border: 1px solid #30363d; border-radius: 6px; box-sizing: border-box; }
    </style>
</head>
<body>
    <div class="container">
        <h2 style="color:var(--accent); text-align:center;">ZEEPER PAY v5</h2>
        <div id="catalog">
            {% for p in produtos %}
            <div class="product-card">
                <div><b>{{ p.nome }}</b><br><span style="color:var(--accent)">{{ p.preco }} MT</span></div>
                <button class="buy-btn" onclick="openPay('{{ p.nome }}', '{{ p.preco }}')">PAGAR</button>
            </div>
            {% endfor %}
        </div>
        <div id="paymentModal" class="modal">
            <h3 id="p_name"></h3>
            <select id="provider">
                <option value="mpesa">M-PESA</option>
                <option value="emola">e-MOLA</option>
                <option value="mkesh">m-KESH</option>
                <option value="banco">BANCO</option>
            </select>
            <input type="text" id="phone" placeholder="Número/Referência">
            <button class="buy-btn" style="width:100%" onclick="executar()">FINALIZAR COMPRA</button>
            <div id="status" style="margin-top:10px; text-align:center;"></div>
        </div>
    </div>
    <script>
        let currentP = 0;
        function openPay(n, p) {
            document.getElementById('paymentModal').style.display = 'block';
            document.getElementById('p_name').innerText = n;
            currentP = p;
        }
        async function executar() {
            document.getElementById('status').innerHTML = "⏳ Orquestrando...";
            const payload = {
                provider: document.getElementById('provider').value,
                phone: document.getElementById('phone').value,
                amount: currentP,
                ref: "TX" + Date.now()
            };
            const r = await fetch('/api/pay', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify(payload)
            });
            const res = await r.json();
            if(res.code === "INS-0") {
                document.getElementById('status').innerHTML = "✅ Sucesso! Redirecionando...";
                setTimeout(() => { window.location.href = '/dashboard'; }, 2000);
            }
        }
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_V5_FIXED, produtos=PRODUTOS)

@app.route('/api/pay', methods=['POST'])
def api_pay():
    data = request.json
    cid = "ZEEP" + str(int(time.time()))[-5:]
    tx = {
        "id": cid, "ref": data['ref'], "provider": data['provider'],
        "amount": float(data['amount']), "status": "PENDING",
        "time": datetime.now().strftime("%H:%M:%S")
    }
    save_tx(tx)
    threading.Thread(target=simulate_webhook, args=(cid,)).start()
    return jsonify({"code": "INS-0", "id": cid})

@app.route('/dashboard')
def dashboard():
    init_ledger() # Garante que não abre página branca se o ficheiro for novo
    with open(LEDGER_FILE, "r") as f:
        txs = json.load(f).get('txs', [])
    
    def calc(p): return sum(t['amount'] for t in txs if t['provider'] == p and t['status'] == 'CONFIRMED')
    
    v_mpesa, v_emola, v_mkesh, v_banco = calc('mpesa'), calc('emola'), calc('mkesh'), calc('banco')
    total = v_mpesa + v_emola + v_mkesh + v_banco

    return render_template_string("""
    <body style="background:#010409; color:#c9d1d9; font-family:sans-serif; padding:20px;">
        <h2 style="color:#58a6ff;">📊 Auditoria Zeeper v5</h2>
        <div style="background:#238636; padding:15px; border-radius:10px; text-align:center; margin-bottom:15px;">
            <small>TOTAL LIQUIDADO</small><h1>{{ total }} MT</h1>
        </div>
        <div style="display:grid; grid-template-columns: 1fr 1fr; gap:10px; margin-bottom:20px;">
            <div style="background:#161b22; padding:10px; border-radius:8px; border-bottom:3px solid #ef4444;">M-PESA: {{ v_mpesa }}</div>
            <div style="background:#161b22; padding:10px; border-radius:8px; border-bottom:3px solid #fbbf24;">e-MOLA: {{ v_emola }}</div>
            <div style="background:#161b22; padding:10px; border-radius:8px; border-bottom:3px solid #10b981;">m-KESH: {{ v_mkesh }}</div>
            <div style="background:#161b22; padding:10px; border-radius:8px; border-bottom:3px solid #38bdf8;">BANCO: {{ v_banco }}</div>
        </div>
        <table style="width:100%; border-collapse:collapse; background:#0d1117;">
            <tr style="border-bottom:1px solid #30363d; color:gray;"><th>ID</th><th>PROV</th><th>VALOR</th><th>STATUS</th></tr>
            {% for t in txs|reverse %}
            <tr style="border-bottom:1px solid #161b22;">
                <td style="padding:8px;">{{ t.id }}</td><td>{{ t.provider|upper }}</td><td>{{ t.amount }}</td>
                <td style="color:{{ '#3fb950' if t.status == 'CONFIRMED' else '#e3b341' }}">{{ t.status }}</td>
            </tr>
            {% endfor %}
        </table>
        <br><a href="/" style="color:#58a6ff;">← Voltar</a>
    </body>
    """, total=total, v_mpesa=v_mpesa, v_emola=v_emola, v_mkesh=v_mkesh, v_banco=v_banco, txs=txs)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)