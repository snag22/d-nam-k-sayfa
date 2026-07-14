from flask import Flask, request, jsonify, render_template_string
import pymssql

app = Flask(__name__)

def get_dynamic_connection(config):
    try:
        conn = pymssql.connect(
            server=config.get('server'),
            port=int(config.get('port', 1433)),
            database=config.get('database'),
            user=config.get('user'),
            password=config.get('password'),
            tds_version="7.3",
            timeout=10
        )
        return conn
    except Exception as e:
        return None

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="tr" data-theme="dark">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Universal SQL Analytics Suite</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&display=swap" rel="stylesheet">
    <style>
        :root[data-theme="dark"] { --bg-base: #090d16; --bg-surface: #111827; --border: #1f2937; --text-primary: #f9fafb; --text-secondary: #9ca3af; --primary: #6366f1; --primary-glow: rgba(99, 102, 241, 0.15); --success: #10b981; --danger: #f43f5e; }
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { background: var(--bg-base); color: var(--text-primary); font-family: 'Inter', sans-serif; padding: 40px 20px; display: flex; justify-content: center; }
        .dashboard-container { width: 100%; max-width: 1400px; background: var(--bg-surface); border: 1px solid var(--border); border-radius: 24px; overflow: hidden; padding: 30px; }
        header { margin-bottom: 30px; border-bottom: 1px solid var(--border); padding-bottom: 20px; }
        h1 { font-size: 24px; background: linear-gradient(to right, #818cf8, #34d399); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
        .config-panel { background: rgba(255, 255, 255, 0.01); border: 1px solid var(--border); border-radius: 16px; padding: 20px; margin-bottom: 25px; }
        .config-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 15px; }
        .field-group { display: flex; flex-direction: column; gap: 6px; }
        .field-group label { font-size: 11px; font-weight: 700; color: var(--text-secondary); text-transform: uppercase; }
        input, select { width: 100%; padding: 12px; border-radius: 8px; border: 1px solid var(--border); background: #05070c; color: white; outline: none; }
        input:focus { border-color: var(--primary); }
        .btn { padding: 12px 20px; border-radius: 8px; border: none; cursor: pointer; font-weight: 600; background: var(--primary); color: white; }
        .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-bottom: 25px; }
        .table-responsive { width: 100%; overflow-x: auto; margin-top: 20px; border: 1px solid var(--border); border-radius: 12px; }
        table { width: 100%; border-collapse: collapse; text-align: left; }
        th, td { padding: 14px; border-bottom: 1px solid var(--border); }
        th { background: #05070c; color: var(--text-secondary); font-size: 11px; text-transform: uppercase; }
        .error { color: var(--danger); background: rgba(244, 63, 94, 0.1); padding: 15px; border-radius: 8px; margin-top: 15px; display:none; }
    </style>
</head>
<body>
    <div class="dashboard-container">
        <header>
            <h1>Universal SQL Analytics Suite</h1>
            <p style="color:var(--text-secondary); font-size:13px;">Bağlanmak istediğiniz SQL Server bilgilerini giriniz.</p>
        </header>

        <div class="config-panel">
            <div class="config-grid">
                <div class="field-group">
                    <label>Sunucu IP / Adresi (Server)</label>
                    <input type="text" id="db_server" placeholder="Örn: 85.105.xx.xx">
                </div>
                <div class="field-group">
                    <label>Port</label>
                    <input type="text" id="db_port" value="1433">
                </div>
                <div class="field-group">
                    <label>Veritabanı Adı (Database)</label>
                    <input type="text" id="db_name" placeholder="Örn: gastropos">
                </div>
                <div class="field-group">
                    <label>Kullanıcı Adı (User)</label>
                    <input type="text" id="db_user" placeholder="sa">
                </div>
                <div class="field-group">
                    <label>Şifre (Password)</label>
                    <input type="password" id="db_password" placeholder="••••••">
                </div>
            </div>
            <div style="margin-top: 15px; text-align: right;">
                <button class="btn" onclick="loadAllViews()">🔌 Sunucuya Bağlan ve View Listele</button>
            </div>
        </div>

        <div class="grid-2">
            <div class="field-group">
                <label>Veri Kaynağı (View)</label>
                <select id="view" onchange="loadColumns()">
                    <option value="">-- Önce Sunucuya Bağlanın --</option>
                </select>
            </div>
            <div class="field-group">
                <label>Kolonlar</label>
                <select id="kolonlar" multiple style="height: 100px;"></select>
            </div>
        </div>

        <button class="btn" style="width:100%; background:#10b981;" onclick="getReport()">⚡ Raporu Oluştur</button>
        <div id="error-box" class="error"></div>

        <div class="table-responsive" id="report-wrapper" style="display:none;">
            <table id="report-table"></table>
        </div>
    </div>

    <script>
        function getDbCredentials() {
            return {
                server: document.getElementById("db_server").value,
                port: document.getElementById("db_port").value,
                database: document.getElementById("db_name").value,
                user: document.getElementById("db_user").value,
                password: document.getElementById("db_password").value
            };
        }

        async function loadAllViews() {
            const errBox = document.getElementById("error-box");
            errBox.style.display = "none";
            try {
                const res = await fetch('/get_all_views', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(getDbCredentials())
                });
                const data = await res.json();
                if (data.error) { errBox.innerText = data.error; errBox.style.display="block"; return; }
                
                const sel = document.getElementById("view");
                sel.innerHTML = "<option value=''>-- View Seçin --</option>";
                data.forEach(v => { sel.innerHTML += `<option value="${v}">${v}</option>`; });
                alert("Bağlantı Başarılı! View'ler yüklendi.");
            } catch { errBox.innerText = "Sunucuya erişilemedi."; errBox.style.display="block"; }
        }

        async function loadColumns() {
            const view = document.getElementById("view").value;
            if (!view) return;
            try {
                const res = await fetch(`/get_columns?view=${encodeURIComponent(view)}`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(getDbCredentials())
                });
                const cols = await res.json();
                const sel = document.getElementById("kolonlar");
                sel.innerHTML = "";
                cols.forEach(c => { sel.innerHTML += `<option value="${c}">${c}</option>`; });
            } catch {}
        }

        async function getReport() {
            const view = document.getElementById("view").value;
            const cols = Array.from(document.getElementById("kolonlar").selectedOptions).map(o => o.value);
            if(!view || cols.length === 0) return alert("Seçimleri yapın.");
            
            const payload = { ...getDbCredentials(), view: view, columns: cols };
            try {
                const res = await fetch('/get_report', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });
                const data = await res.json();
                if(data.error) return alert(data.error);

                let html = "<thead><tr>";
                data.columns.forEach(c => html += `<th>${c}</th>`);
                html += "</tr></thead><tbody>";
                data.rows.forEach(r => {
                    html += "<tr>";
                    r.forEach(cell => html += `<td>${cell !== null ? cell : ''}</td>`);
                    html += "</tr>";
                });
                html += "</tbody>";
                document.getElementById("report-table").innerHTML = html;
                document.getElementById("report-wrapper").style.display = "block";
            } catch {}
        }
    </script>
</body>
</html>"""

@app.route('/')
def index(): return render_template_string(HTML_TEMPLATE)

@app.route('/get_all_views', methods=['POST'])
def get_all_views():
    config = request.json
    conn = get_dynamic_connection(config)
    if not conn: return jsonify({"error": "SQL Server'a bağlanılamadı. Bilgileri ve uzak bağlantı izinlerini kontrol edin."})
    cur = conn.cursor()
    cur.execute("SELECT name FROM sys.views ORDER BY name")
    views = [row[0] for row in cur.fetchall()]
    conn.close()
    return jsonify(views)

@app.route('/get_columns', methods=['POST'])
def get_columns():
    config = request.json
    view_name = request.args.get('view')
    conn = get_dynamic_connection(config)
    cur = conn.cursor()
    cur.execute(f"SELECT TOP 0 * FROM [{view_name}]")
    columns = [col[0] for col in cur.description]
    conn.close()
    return jsonify(columns)

@app.route('/get_report', methods=['POST'])
def get_report():
    config = request.json
    view_name = config.get('view')
    columns = config.get('columns', [])
    conn = get_dynamic_connection(config)
    cur = conn.cursor()
    safe_cols = ", ".join([f"[{c}]" for c in columns])
    cur.execute(f"SELECT TOP 500 {safe_cols} FROM [{view_name}]")
    rows = cur.fetchall()
    conn.close()
    return jsonify({"columns": columns, "rows": rows})