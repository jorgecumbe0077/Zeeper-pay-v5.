import os, json, time, threading
from datetime import datetime
from flask import Flask, render_template_string, request, jsonify

app = Flask(__name__)
LEDGER_FILE = "zeeper_v5_final.json"

PRODUTOS = [
    {"id": 1, "nome": "Arroz 5kg (Nacional)", "preco": 380.0},
    {"id": 2, "nome": "Açúcar Castanho 1kg", "preco": 85.0},
    {"id": 3, "nome": "Frango Inteiro (Kg)", "preco": 280.0},
    {"id": 4, "nome": "Óleo de Cozinha 1L", "preco": 145.0},
    {"id": 5, "nome": "Recarga Vodacom/Tmcel", "preco": 100.0}
]

def init_ledger():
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
    time.sleep(3)
    if os.path.exists(LEDGER_FILE):
        with open(LEDGER_FILE, "r+") as f:
            data = json.load(f)
            for tx in data['txs']:
                if tx['id'] == cid: tx['status'] = "CONFIRMED"
            f.seek(0)
            json.dump(data, f, indent=4)
            f.truncate()

HTML_V5_MINIMAL = """
<!DOCTYPE html>
<html lang="pt">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Zeeper Pay v5 | The Corrector</title>
    <style>
        :root { --bg: #0d1117; --card: #161b22; --accent: #58a6ff; --success: #238636; --text: #c9d1d9; --err: #f85149; }
        body { background: var(--bg); color: var(--text); font-family: 'Segoe UI', sans-serif; margin: 0; padding: 15px; }
        .container { max-width: 500px; margin: auto; }
        .header { text-align: center; border-bottom: 1px solid #30363d; padding-bottom: 15px; margin-bottom: 20px; }
        .nav-buttons { display: flex; justify-content: space-around; margin-bottom: 25px; gap: 10px; }
        .btn-info { flex: 1; padding: 10px; border-radius: 8px; border: 1px solid #30363d; background: var(--card); color: var(--text); cursor: pointer; font-size: 11px; font-weight: bold; text-align: center; }
        .product-card { background: var(--card); border: 1px solid #30363d; border-radius: 12px; padding: 15px; margin-bottom: 10px; display: flex; justify-content: space-between; align-items: center; }
        .buy-btn { background: var(--success); color: white; border: none; padding: 10px 20px; border-radius: 8px; cursor: pointer; font-weight: bold; }
        .modal { background: var(--card); border: 2px solid var(--accent); border-radius: 15px; padding: 25px; display: none; position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%); z-index: 100; width: 85%; }
        input, select { width: 100%; padding: 12px; margin: 10px 0; background: #010409; color: white; border: 1px solid #30363d; border-radius: 8px; font-size: 16px; }
        .contact-btn { display: block; background: var(--accent); color: #0d1117; text-align: center; text-decoration: none; margin-top: 25px; padding: 15px; border-radius: 12px; font-weight: bold; }
        footer { text-align: center; margin-top: 40px; font-size: 11px; color: #8b949e; border-top: 1px solid #30363d; padding-top: 20px; }
        .info-panel { display: none; background: #010409; border: 1px solid var(--accent); border-radius: 8px; padding: 15px; margin-bottom: 20px; font-size: 13px; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1 style="margin:0; font-size: 26px; color: var(--accent);">ZEEPER PAY v5</h1>
            <small style="color:gray;">Orquestração Universal</small>
        </div>
        <div class="nav-buttons">
            <div class="btn-info" onclick="toggleInfo('problem')">⚠️ O PROBLEMA</div>
            <div class="btn-info" onclick="toggleInfo('solution')">💎 A SOLUÇÃO</div>
            <a href="/dashboard" class="btn-info" style="text-decoration:none; color:var(--success); border-color:var(--success);">📊 AUDITORIA</a>
        </div>
        <div id="problem" class="info-panel" style="border-color: var(--err);">
            <b style="color:var(--err);">FRAGMENTAÇÃO CRÍTICA:</b><br>
            Carteiras móveis não comunicam entre si. Lojistas perdem vendas. O custo de servidores devora o lucro.
        </div>
        <div id="solution" class="info-panel">
            <b style="color:var(--success);">UNIFICAÇÃO ZEEPER:</b><br>
            Motor único para M-Pesa, e-Mola, m-Kesh e Bancos. Processamento local. Custo infraestrutura: 0 MT.
        </div>
        <div id="catalog">
            {% for p in produtos %}
            <div class="product-card">
                <div><b>{{ p.nome }}</b><br><span style="color:var(--accent);">{{ p.preco }} MT</span></div>
                <button class="buy-btn" onclick="openPay('{{ p.nome }}', '{{ p.preco }}')">PAGAR</button>
            </div>
            {% endfor %}
        </div>
        <div id="paymentModal" class="modal">
            <h3 id="p_name" style="margin-top:0; color:var(--accent);"></h3>
            <select id="provider" onchange="updatePrefix()">
                <option value="mpesa">M-PESA (Vodacom)</option>
                <option value="emola">e-MOLA (Movitel)</option>
                <option value="mkesh">m-KESH (Tmcel)</option>
                <option value="banco">CONTA BANCÁRIA</option>
            </select>
            <input type="text" id="phone" value="840000000">
            <button class="buy-btn" style="width:100%;" onclick="executar()">FINALIZAR COMPRA</button>
            <button onclick="document.getElementById('paymentModal').style.display='none'" style="background:transparent; color:gray; border:none; width:100%; margin-top:15px; cursor:pointer;">Cancelar</button>
            <div id="status" style="margin-top:15px; text-align:center;"></div>
        </div>
        <a href="tel:+258876100567" class="contact-btn">📞 LIGAR AO CORRECTOR: 876100567</a>
        <footer>
            <p>© 2026 Jorge Cumbe - (The Corrector)</p>
        </footer>
    </div>
    <script>
        let currentP = 0;
        function toggleInfo(id) {
            const panel = document.getElementById(id);
            const other = id === 'problem' ? 'solution' : 'problem';
            document.getElementById(other).style.display = 'none';
            panel.style.display = panel.style.display === 'block' ? 'none' : 'block';
        }
        function updatePrefix() {
            const prov = document.getElementById('provider').value;
            const input = document.getElementById('phone');
            if(prov === 'mpesa') input.value = "840000000";
            else if(prov === 'emola') input.value = "860000000";
            else if(prov === 'mkesh') input.value = "820000000";
            else if(prov === 'banco') input.value = "4333 0000 0000 0000";
        }
        function openPay(n, p) {
            document.getElementById('paymentModal').style.display = 'block';
            document.getElementById('p_name').innerText = n;
            currentP = p;
            updatePrefix();
        }
        async function executar() {
            document.getElementById('status').innerHTML = "Processando...";
            const payload = {
                provider: document.getElementById('provider').value,
                phone: document.getElementById('phone').value,
                amount: currentP,
                ref: "UNIF" + Math.floor(Math.random() * 10000)
            };
            const r = await fetch('/api/pay', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify(payload)
            });
            const res = await r.json();
            if(res.code === "INS-0") {
                document.getElementById('status').innerHTML = "<span style='color:var(--success)'>Sucesso!</span>";
                setTimeout(() => { window.location.href = '/dashboard'; }, 1500);
            }
        }
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_V5_MINIMAL, produtos=PRODUTOS)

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
    init_ledger()
    with open(LEDGER_FILE, "r") as f:
        txs = json.load(f).get('txs', [])
    def calc(p): return sum(t['amount'] for t in txs if t['provider'] == p and t['status'] == 'CONFIRMED')
    v_mpesa, v_emola, v_mkesh, v_banco = calc('mpesa'), calc('emola'), calc('mkesh'), calc('banco')
    total = v_mpesa + v_emola + v_mkesh + v_banco
    return render_template_string("""
    <body style="background:#0d1117; color:#c9d1d9; font-family:sans-serif; padding:20px;">
        <h2 style="color:#58a6ff; text-align:center;">📊 Auditoria</h2>
        <div style="background:#238636; padding:20px; border-radius:15px; text-align:center; margin-bottom:20px;">
            <small>FLUXO TOTAL</small><h1>{{ total }} MT</h1>
        </div>
        <div style="display:grid; grid-template-columns: 1fr 1fr; gap:10px;">
            <div style="background:#161b22; padding:15px; border-radius:10px;"><b>M-PESA</b><br>{{ v_mpesa }}</div>
            <div style="background:#161b22; padding:15px; border-radius:10px;"><b>e-MOLA</b><br>{{ v_emola }}</div>
            <div style="background:#161b22; padding:15px; border-radius:10px;"><b>m-KESH</b><br>{{ v_mkesh }}</div>
            <div style="background:#161b22; padding:15px; border-radius:10px;"><b>BANCO</b><br>{{ v_banco }}</div>
        </div>
        <table style="width:100%; margin-top:20px; background:#161b22; border-radius:10px; border-collapse:collapse;">
            {% for t in txs|reverse %}
            <tr style="border-bottom:1px solid #30363d;"><td style="padding:10px;">{{ t.id }}</td><td>{{ t.amount }}</td><td style="color:{{ '#3fb950' if t.status == 'CONFIRMED' else '#e3b341' }}">{{ t.status }}</td></tr>
            {% endfor %}
        </table>
        <br><a href="/" style="color:#58a6ff; display:block; text-align:center;">← Voltar</a>
    </body>
    """, total=total, v_mpesa=v_mpesa, v_emola=v_emola, v_mkesh=v_mkesh, v_banco=v_banco, txs=txs)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
