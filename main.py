import uvicorn
import random
import string
import re
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import mysql.connector

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates", autoescape=False, auto_reload=True)

# ── DB portale (per eventuali usi futuri)
DB_PORTAL = {
    "host": "localhost", "user": "root", "password": "", "database": "myportal"
}

# ── DB quizapp
DB_QUIZ = {
    "host": "localhost", "user": "root", "password": "", "database": "quizapp"
}

def get_connection():
    return mysql.connector.connect(**DB_QUIZ)


# ────────────────────────────────────────────────
#  PORTALE — home e progetti
# ────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def home(req: Request):
    return templates.TemplateResponse("index.html", {"request": req})

@app.get("/teachable", response_class=HTMLResponse)
async def teachable(req: Request):
    return templates.TemplateResponse("teachable.html", {"request": req})


# ────────────────────────────────────────────────
#  QUIZAPP — tutte le route originali, invariate
# ────────────────────────────────────────────────

def genera_codice(n=6):
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=n))

def normalizza(testo):
    testo = testo.lower()
    testo = re.sub(r'[^\w]', '', testo)
    return testo

@app.get("/quiz", response_class=HTMLResponse)
async def quiz_home(req: Request):
    return templates.TemplateResponse("index_quiz.html", {"request": req})

@app.get("/crea", response_class=HTMLResponse)
async def crea_form(req: Request):
    return templates.TemplateResponse("crea_quiz.html", {"request": req})

@app.post("/crea")
async def crea_quiz(titolo: str = Form(...)):
    codice = genera_codice()
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("INSERT INTO quiz (titolo, codice) VALUES (%s, %s)", (titolo, codice))
    conn.commit()
    quiz_id = cur.lastrowid
    cur.close(); conn.close()
    return RedirectResponse(f"/aggiungi-domanda/{quiz_id}", status_code=303)

# ── AGGIUNGI DOMANDA (form) ────────────────────────────────────────────────────
@app.get("/aggiungi-domanda/{quiz_id}", response_class=HTMLResponse)
async def aggiungi_domanda_form(req: Request, quiz_id: int):
    conn = get_connection()
    cur = conn.cursor(dictionary=True) #il cursore restituisce i risultati come dizionari
    cur.execute("SELECT * FROM quiz WHERE id = %s", (quiz_id,))
    quiz = cur.fetchone()
    cur.execute("SELECT * FROM domande WHERE quiz_id = %s", (quiz_id,))
    domande = cur.fetchall()

    for d in domande:
        cur.execute("SELECT * FROM opzioni WHERE domanda_id = %s", (d["id"],))
        d["opzioni"] = cur.fetchall()

    cur.close()
    conn.close()

    return templates.TemplateResponse("aggiungi_domanda.html", {
        "request": req,
        "quiz": quiz,
        "domande": domande
    })


# ── SALVA DOMANDA ──────────────────────────────────────────────────────────────
@app.post("/aggiungi-domanda/{quiz_id}")
async def salva_domanda(
    quiz_id: int,
    testo: str = Form(...),
    tipo: str = Form(...),
    opzione_0: str = Form(default=""),
    opzione_1: str = Form(default=""),
    opzione_2: str = Form(default=""),
    opzione_3: str = Form(default=""),
    corretta_idx: int = Form(default=0),
    risposta_aperta: str = Form(default="")
):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "INSERT INTO domande (quiz_id, testo, tipo) VALUES (%s, %s, %s)",
        (quiz_id, testo, tipo)
    )
    dom_id = cur.lastrowid

    if tipo == "multipla":
        opzioni_lista = [opzione_0, opzione_1, opzione_2, opzione_3]
        for i, testo_op in enumerate(opzioni_lista): #testo_op = testo risposta; enumerate scorre le opzioni per avere valore e indice
            if testo_op.strip(): 
                cur.execute(
                    "INSERT INTO opzioni (domanda_id, testo, corretta) VALUES (%s, %s, %s)",
                    (dom_id, testo_op.strip(), i == corretta_idx)
                )
    else:
        cur.execute(
            "INSERT INTO opzioni (domanda_id, testo, corretta) VALUES (%s, %s, TRUE)",
            (dom_id, risposta_aperta.strip())
        )

    conn.commit()
    cur.close()
    conn.close()
    return RedirectResponse(f"/aggiungi-domanda/{quiz_id}", status_code=303)


# ── ELIMINA DOMANDA ────────────────────────────────────────────────────────────
@app.post("/elimina-domanda/{domanda_id}")
async def elimina_domanda(domanda_id: int, quiz_id: int = Form(...)):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM domande WHERE id = %s", (domanda_id,))
    conn.commit()
    cur.close()
    conn.close()
    return RedirectResponse(f"/aggiungi-domanda/{quiz_id}", status_code=303)


# ── PARTECIPA (form) ───────────────────────────────────────────────────────────
@app.get("/partecipa", response_class=HTMLResponse)
async def partecipa_form(req: Request, errore: str = ""):
    return templates.TemplateResponse("partecipa.html", {
        "request": req,
        "errore": errore
    })


# ── PARTECIPA (cerca quiz) ─────────────────────────────────────────────────────
@app.post("/partecipa")
async def partecipa(nickname: str = Form(...), codice: str = Form(...)):
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT id FROM quiz WHERE codice = %s", (codice.upper().strip(),))
    quiz = cur.fetchone()
    cur.close()
    conn.close()

    if not quiz:
        return RedirectResponse(
            f"/partecipa?errore=Codice+non+valido",
            status_code=303
        )

    # rende piu sicuro il sistema, mandando l'utente alla pagina e mettendo nell'url il nome
    # e per far accettare caratteri speciali
    from urllib.parse import quote
    return RedirectResponse(
        f"/gioca/{quiz['id']}?nickname={quote(nickname)}",
        status_code=303
    )


# ── GIOCA ──────────────────────────────────────────────────────────────────────
@app.get("/gioca/{quiz_id}", response_class=HTMLResponse)
async def gioca(req: Request, quiz_id: int, nickname: str):
    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("SELECT * FROM quiz WHERE id = %s", (quiz_id,))
    quiz = cur.fetchone()

    cur.execute("SELECT * FROM domande WHERE quiz_id = %s", (quiz_id,))
    domande = cur.fetchall()

    for d in domande:
        cur.execute("SELECT id, testo FROM opzioni WHERE domanda_id = %s", (d["id"],))
        d["opzioni"] = cur.fetchall()

    cur.close()
    conn.close()

    return templates.TemplateResponse("gioca.html", {
        "request": req,
        "quiz": quiz,
        "domande": domande,
        "nickname": nickname
    })


# ── VALUTA RISPOSTE ────────────────────────────────────────────────────────────
@app.post("/gioca/{quiz_id}")
async def valuta(req: Request, quiz_id: int, nickname: str = Form(...), tempo_secondi: float = Form(default=None)):
    form_data = await req.form()

    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("SELECT * FROM domande WHERE quiz_id = %s", (quiz_id,))
    domande = cur.fetchall()

    punteggio = 0

    for d in domande:
        risposta_utente = form_data.get(f"domanda_{d['id']}", "").strip()

        if d["tipo"] == "multipla":
            cur.execute(
                "SELECT id FROM opzioni WHERE domanda_id = %s AND corretta = TRUE",
                (d["id"],)
            )
            op = cur.fetchone()
            if op and str(op["id"]) == risposta_utente:
                punteggio += 1
        else:
            cur.execute(
                "SELECT testo FROM opzioni WHERE domanda_id = %s AND corretta = TRUE",
                (d["id"],)
            )
            op = cur.fetchone()
            if op and normalizza(risposta_utente) == normalizza(op["testo"]):
                punteggio += 1

    cur.execute(
        "INSERT INTO sessioni (quiz_id, nickname, punteggio, tempo_secondi) VALUES (%s, %s, %s, %s)",
        (quiz_id, nickname, punteggio, tempo_secondi)
    )
    conn.commit()
    sessione_id = cur.lastrowid

    cur.close()
    conn.close()

    return RedirectResponse(f"/risultati/{sessione_id}", status_code=303)

# ── RISULTATI ──────────────────────────────────────────────────────────────────
@app.get("/risultati/{sessione_id}", response_class=HTMLResponse)
async def risultati(req: Request, sessione_id: int):
    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("""
        SELECT s.id, s.nickname, s.punteggio, s.data_gioco,
               q.titolo, q.id AS quiz_id,
               (SELECT COUNT(*) FROM domande WHERE quiz_id = q.id) AS totale
        FROM sessioni s
        JOIN quiz q ON s.quiz_id = q.id
        WHERE s.id = %s
    """, (sessione_id,))
    sessione = cur.fetchone()

    # Classifica per punteggio DESC e poi per tempo ASC
    cur.execute("""
        SELECT nickname, punteggio, data_gioco, tempo_secondi
        FROM sessioni
        WHERE quiz_id = %s
        ORDER BY punteggio DESC, tempo_secondi ASC
        LIMIT 10
    """, (sessione["quiz_id"],))
    classifica = cur.fetchall()

    cur.close()
    conn.close()

    return templates.TemplateResponse("risultati.html", {
        "request": req,
        "sessione": sessione,
        "classifica": classifica
    })


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)