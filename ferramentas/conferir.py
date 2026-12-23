"""Primeira conferência: compara os eventos futuros com a página de origem. Só lê, não muda nada.
Uso: python3 ferramentas/conferir.py          (os que vencem hoje)
     python3 ferramentas/conferir.py --todos  (todos os futuros)
O que sair em DIVERGE ou LER À MÃO precisa ser aberto e lido por quem faz a rodada. Preço é sempre lido à mão."""
import json, re, subprocess, sys, html, time, unicodedata, datetime as D, pathlib
from concurrent.futures import ThreadPoolExecutor
R = pathlib.Path(__file__).resolve().parent.parent
hoje = (D.datetime.now(D.timezone.utc) - D.timedelta(hours=3)).date()
dia = lambda n: (hoje + D.timedelta(n)).isoformat()
ev = [e for e in json.loads((R / 'events.json').read_text('utf-8')) if (e.get('end') or '9999') >= dia(0)]
def vence(e):
    c = e.get('checado') or ''
    perto = dia(0) <= (e.get('start') or '') <= dia(2)
    return c < dia(0) if perto or e['ver'] == 'confirmar' or 'a confirmar' in e['time'].lower() else c <= dia(-6)
futuros = ev
if '--todos' not in sys.argv: ev = [e for e in ev if vence(e)]
MES = 'janeiro fevereiro marco abril maio junho julho agosto setembro outubro novembro dezembro'.split()
n = lambda s: re.sub(r'\s+', ' ', unicodedata.normalize('NFD', s).encode('ascii', 'ignore').decode().lower())
def abre(u):
    r = subprocess.run(['curl', '-sL', '-m', '18', '-A', 'Mozilla/5.0', '-w', '\n%{http_code}', '--', u], capture_output=True).stdout.decode('utf8', 'ignore')
    time.sleep(.3); b, _, s = r.rpartition('\n')
    return u, s, n(html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'(?s)<(script|style|svg).*?</\1>', ' ', b))))
# abre o link de todos os futuros, todo dia: página que saiu do ar tira o evento da vista
with ThreadPoolExecutor(6) as p: pg = {u: (s, t) for u, s, t in p.map(abre, sorted({e['url'] for e in futuros}))}
morta = lambda e: pg[e['url']][0] in ('404', '410') or re.search(r'evento nao encontrado|evento que voce tentou acessar nao esta disponivel|pagina nao encontrada', pg[e['url']][1])
fora = [e for e in futuros if e['ver'] != 'confirmar' and morta(e)]
def tem_hora(t, h, m): return re.search(rf'(?<!\d)0?{h}(:{m}|h{m}' + (r'|h(?!\d)' if m == '00' else '') + ')', t)
ok, div, mao = [], [], []
for e in ev:
    s, t = pg[e['url']]; q = []
    if s != '200' or len(t) < 250:
        (div if s in ('404', '410') else mao).append((e, ['página saiu do ar' if s in ('404', '410') else f'a página não abriu para leitura simples ({s})'])); continue
    w = [x for x in re.findall(r'[a-z0-9]{4,}', n(e['name'])) if x not in ('show', 'banda', 'especial', 'turne', 'florianopolis')]
    if w and sum(x in t for x in w) / len(w) < .5: q.append('nome não encontrado')
    if e.get('start') and e['cat'] != 'Exposição':
        a, m, d = e['start'].split('-'); k = MES[int(m) - 1]
        f = re.search(r'data: (\d\d/\d\d/\d{4})', t)
        if f and f[1] != f'{d}/{m}/{a}': q.append(f'a página diz data {f[1]}')
        elif not f and not re.search(rf'(?<!\d)0?{int(d)}(/{m}|/{int(m)}/|\.{m}| ?(de )?{k[:3]}| (a|e) \d)', t): q.append('data não encontrada')
    hs = [(int(h), m or '00') for h, m in re.findall(r'(\d{1,2})h(\d\d)?', e['time'])]
    for h, m in hs:
        if not tem_hora(t, h, m): q.append(f'horário {h}h{m if m != "00" else ""} não encontrado')
    f = re.search(r'horario do show: (\d\d):(\d\d)', t)
    if f and (int(f[1]), f[2]) not in hs: q.append(f'a página diz show às {f[1]}:{f[2]}')
    if re.search(r'evento (foi )?(cancelado|adiado)|show (foi )?(cancelado|adiado)', t): q.append('a página fala em cancelamento ou adiamento')
    (div if q else ok).append((e, q))
print(f'\nLINK FORA DO AR (ache outra fonte ou mude para ver "confirmar"): {len(fora)}')
for e in fora: print(f"- {e['id']} | {e.get('start')} | {e['url']}")
for nome, l in (('DIVERGE', div), ('LER À MÃO', mao)):
    print(f'\n{nome}: {len(l)}')
    for e, q in l: print(f"- {e['id']} | {e.get('start')} | {e['time']} | {'; '.join(q)} | {e['url']}")
print(f'\nCONFERE (nome, data e horário): {len(ok)} de {len(ev)}')
print(' '.join(e['id'] for e, _ in ok))
