"""
Transcritor de Áudio (WhisperX)
Converte arquivos de áudio em texto, com saída em vários formatos.

Como usar (para quem não é técnico):
  1. Clique em "Selecionar" e escolha o arquivo de áudio.
  2. Marque os formatos de saída desejados (TXT, SRT, etc.).
  3. Escolha a pasta onde os arquivos serão salvos.
  4. Clique em "Transcrever áudio" e aguarde.

Requisitos (instalar uma única vez):
  pip install whisperx python-docx
  E o FFmpeg instalado no sistema (https://ffmpeg.org).
"""

import os
import threading
import traceback
import subprocess
import tkinter as tk
from tkinter import filedialog, messagebox, ttk


# ── Cores da interface ────────────────────────────────────────────────────────
_AZUL   = "#1A3A5C"
_AZUL2  = "#2E86C1"
_CINZA  = "#F2F3F4"
_BRANCO = "#FFFFFF"

# Formatos de saída oferecidos: rótulo amigável -> chave interna
_FORMATOS = [
    ("TXT  (texto simples)",          "txt"),
    ("SRT  (legenda p/ vídeo)",       "srt"),
    ("VTT  (legenda web)",            "vtt"),
    ("DOCX (Word)",                   "docx"),
    ("JSON (dados completos)",        "json"),
    ("TSV  (planilha/tempo)",         "tsv"),
]

# Extensões de áudio aceitas
_EXTS_AUDIO = "*.mp3 *.wav *.m4a *.aac *.ogg *.flac *.wma *.opus *.mp4 *.mkv *.mov"


# ── Núcleo: transcrição com WhisperX ─────────────────────────────────────────
def transcrever(audio_path, formatos, pasta_saida, modelo, idioma, report):
    """
    Executa a transcrição e grava os arquivos nos formatos selecionados.
    `report(msg=None, pct=None, marquee=False)` atualiza a interface:
      - msg     : texto de status;
      - pct     : valor de 0 a 100 para a barra de progresso (modo determinado);
      - marquee : True liga a animação contínua (etapa sem percentual previsível).
    Retorna a lista de caminhos gerados.
    """
    # Importação adiada: a janela abre rápido mesmo sem as libs carregadas.
    report("Carregando bibliotecas...", pct=5)
    import whisperx
    import torch

    device = "cuda" if torch.cuda.is_available() else "cpu"
    compute_type = "float16" if device == "cuda" else "int8"
    lang = idioma.strip() or None

    report(f"Carregando modelo '{modelo}' ({device.upper()})...", pct=15)
    model = whisperx.load_model(modelo, device, compute_type=compute_type, language=lang)

    report("Lendo o áudio...", pct=25)
    audio = whisperx.load_audio(audio_path)

    report("Transcrevendo (pode demorar)...", marquee=True)
    batch_size = 16 if device == "cuda" else 4
    result = model.transcribe(audio, batch_size=batch_size, language=lang)
    detected_lang = result.get("language", lang or "pt")

    # Alinhamento: timestamps mais precisos (essencial para legendas).
    report("Refinando os tempos das falas...", marquee=True)
    try:
        model_a, metadata = whisperx.load_align_model(
            language_code=detected_lang, device=device
        )
        result = whisperx.align(
            result["segments"], model_a, metadata, audio, device,
            return_char_alignments=False,
        )
    except Exception:
        # Idioma sem modelo de alinhamento: segue com os tempos originais.
        traceback.print_exc()
    result["language"] = detected_lang

    # ── Escrita dos arquivos ─────────────────────────────────────────────────
    report("Gerando os arquivos...", pct=80)
    os.makedirs(pasta_saida, exist_ok=True)
    base = os.path.splitext(os.path.basename(audio_path))[0]
    gerados = []

    writer_opts = {
        "max_line_width": None,
        "max_line_count": None,
        "highlight_words": False,
    }

    total_fmt = len(formatos)
    for i, fmt in enumerate(formatos):
        # Distribui os 20% finais (80 -> 100) entre os formatos selecionados.
        pct = 80 + int((i + 1) / total_fmt * 20)
        report(f"Gerando arquivo .{fmt}...", pct=pct)
        if fmt == "docx":
            destino = os.path.join(pasta_saida, base + ".docx")
            _escrever_docx(result, destino)
        else:
            from whisperx.utils import get_writer
            writer = get_writer(fmt, pasta_saida)
            writer(result, audio_path, writer_opts)
            destino = os.path.join(pasta_saida, base + "." + fmt)
        gerados.append(destino)

    report("Concluído!", pct=100)
    return gerados


def _escrever_docx(result, destino):
    """Gera um documento Word com o texto transcrito, parágrafo por fala."""
    from docx import Document
    from docx.shared import Pt

    doc = Document()
    titulo = doc.add_heading("Transcrição de Áudio", level=1)
    titulo.alignment = 1  # centralizado

    for seg in result.get("segments", []):
        texto = (seg.get("text") or "").strip()
        if not texto:
            continue
        p = doc.add_paragraph()
        ini = _fmt_tempo(seg.get("start"))
        fim = _fmt_tempo(seg.get("end"))
        if ini and fim:
            marca = p.add_run(f"[{ini} – {fim}]  ")
            marca.bold = True
            marca.font.size = Pt(9)
        p.add_run(texto)

    doc.save(destino)


def _fmt_tempo(segundos):
    """Converte segundos em mm:ss (ou hh:mm:ss)."""
    if segundos is None:
        return ""
    s = int(segundos)
    h, resto = divmod(s, 3600)
    m, s = divmod(resto, 60)
    return f"{h:02d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


# ── Janela de conclusão ──────────────────────────────────────────────────────
def _gui_concluido(parent, gerados, on_ok=None):
    win = tk.Toplevel(parent)
    win.title("Transcritor – Concluído")
    win.resizable(False, False)
    win.configure(bg=_AZUL)
    win.attributes("-topmost", True)
    win.after(200, lambda: win.attributes("-topmost", False))
    win.grab_set()
    w, h = 540, 420
    sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
    win.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

    tk.Label(win, text="TRANSCRITOR DE ÁUDIO",
             bg=_AZUL, fg=_BRANCO, font=("Arial", 11, "bold")).pack(pady=(16, 2))
    tk.Label(win, text="Transcrição concluída com sucesso!",
             bg=_AZUL, fg="#BDD7EE", font=("Arial", 9)).pack(pady=(0, 12))

    frame = tk.Frame(win, bg=_CINZA)
    frame.pack(fill="both", expand=True, padx=20, pady=0)

    tk.Label(frame, text="✅", bg=_CINZA, font=("Arial", 28)).pack(pady=(14, 4))
    tk.Label(frame, text=f"{len(gerados)} arquivo(s) gerado(s)",
             bg=_CINZA, fg=_AZUL, font=("Arial", 10, "bold")).pack()

    pasta = os.path.dirname(os.path.abspath(gerados[0])) if gerados else os.path.expanduser("~")

    path_frame = tk.Frame(frame, bg="#E8EFF7", relief="solid", bd=1)
    path_frame.pack(fill="x", padx=20, pady=(14, 4))
    tk.Label(path_frame, text="Arquivos salvos em:",
             bg="#E8EFF7", fg="#555555", font=("Arial", 8)
             ).pack(anchor="w", padx=10, pady=(6, 0))
    tk.Label(path_frame, text=pasta,
             bg="#E8EFF7", fg=_AZUL, font=("Arial", 8, "bold"),
             wraplength=460, justify="left"
             ).pack(anchor="w", padx=10, pady=(0, 4))
    nomes = "   •   ".join(os.path.basename(g) for g in gerados)
    tk.Label(path_frame, text=nomes, bg="#E8EFF7", fg="#555555",
             font=("Arial", 8), wraplength=460, justify="left"
             ).pack(anchor="w", padx=10, pady=(0, 4))

    def _abrir_pasta():
        try:
            subprocess.Popen(f'explorer "{pasta}"')
        except Exception:
            pass

    tk.Button(path_frame, text="📁  Abrir pasta",
              bg=_AZUL2, fg=_BRANCO, font=("Arial", 8, "bold"),
              relief="flat", cursor="hand2", padx=8, pady=3,
              command=_abrir_pasta
              ).pack(anchor="w", padx=10, pady=(0, 8))

    tk.Frame(win, bg=_AZUL2, height=1).pack(fill="x")
    btn_frame = tk.Frame(win, bg=_AZUL)
    btn_frame.pack(fill="x")

    def _ok():
        win.destroy()
        if on_ok:
            on_ok()
        parent.deiconify()

    tk.Button(btn_frame, text="  OK  ",
              bg=_AZUL2, fg=_BRANCO, font=("Arial", 10, "bold"),
              relief="flat", cursor="hand2", padx=20, pady=7,
              command=_ok).pack(pady=10)

    tk.Frame(win, bg=_AZUL2, height=1).pack(fill="x")
    foot = tk.Frame(win, bg="#152848")
    foot.pack(fill="x")
    tk.Label(foot, text="CIGD – Coordenadoria de Inteligência e Governança de Dados",
             bg="#152848", fg="#BDD7EE", font=("Arial", 8, "bold")).pack(pady=(5, 1))
    tk.Label(foot, text="Coordenadora: Gabriela Leite – ramal 8184   |   Autor: Geraldo Neto – ramal 6404",
             bg="#152848", fg="#8CA9CC", font=("Arial", 8)).pack(pady=(0, 5))

    parent.wait_window(win)


# ── Main ─────────────────────────────────────────────────────────────────────
def main():
    root = tk.Tk()
    root.title("Transcritor de Áudio")
    root.resizable(False, False)
    root.configure(bg=_AZUL)
    root.attributes("-topmost", True)
    root.after(400, lambda: root.attributes("-topmost", False))

    w, h = 640, 660
    root.update_idletasks()
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    root.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")

    # ── Topo ─────────────────────────────────────────────────────────────────
    tk.Label(root, text="TRANSCRITOR DE ÁUDIO",
             bg=_AZUL, fg=_BRANCO, font=("Arial", 13, "bold")).pack(pady=(16, 2))
    tk.Label(root, text="Converte áudio em texto • Tecnologia WhisperX",
             bg=_AZUL, fg="#BDD7EE", font=("Arial", 9)).pack(pady=(0, 12))

    # ── Área de conteúdo ─────────────────────────────────────────────────────
    frame = tk.Frame(root, bg=_CINZA)
    frame.pack(fill="both", expand=True, padx=20, pady=0)
    frame.columnconfigure(0, weight=1)

    var_audio  = tk.StringVar()
    var_pasta  = tk.StringVar(value=os.path.join(os.path.expanduser("~"), "Desktop"))
    var_status = tk.StringVar()
    var_modelo = tk.StringVar(value="large-v3")
    var_idioma = tk.StringVar(value="pt")
    fmt_vars   = {chave: tk.BooleanVar(value=(chave in ("txt", "srt")))
                  for _, chave in _FORMATOS}

    # 1 ─ Arquivo de áudio
    tk.Label(frame, text="1.  Arquivo de áudio", bg=_CINZA, fg=_AZUL,
             font=("Arial", 9, "bold"), anchor="w"
             ).grid(row=0, column=0, columnspan=2, sticky="w", padx=12, pady=(14, 0))
    tk.Entry(frame, textvariable=var_audio, width=52, font=("Arial", 9),
             bg=_BRANCO, relief="solid", bd=1
             ).grid(row=1, column=0, padx=(12, 4), pady=(3, 0), sticky="ew")

    def escolher_audio():
        p = filedialog.askopenfilename(
            title="Selecione o arquivo de áudio",
            filetypes=[("Áudio/Vídeo", _EXTS_AUDIO), ("Todos", "*.*")],
        )
        if p:
            var_audio.set(p)

    tk.Button(frame, text="📂 Selecionar", bg=_AZUL2, fg=_BRANCO,
              font=("Arial", 9, "bold"), relief="flat", cursor="hand2",
              command=escolher_audio
              ).grid(row=1, column=1, padx=(0, 12), pady=(3, 0))

    # 2 ─ Formatos de saída
    tk.Label(frame, text="2.  Formatos de saída", bg=_CINZA, fg=_AZUL,
             font=("Arial", 9, "bold"), anchor="w"
             ).grid(row=2, column=0, columnspan=2, sticky="w", padx=12, pady=(16, 0))

    box = tk.Frame(frame, bg=_BRANCO, relief="solid", bd=1)
    box.grid(row=3, column=0, columnspan=2, sticky="ew", padx=12, pady=(3, 0))
    for i, (rotulo, chave) in enumerate(_FORMATOS):
        tk.Checkbutton(box, text=rotulo, variable=fmt_vars[chave],
                       bg=_BRANCO, fg="#333333", font=("Arial", 9),
                       activebackground=_BRANCO, anchor="w", selectcolor=_BRANCO
                       ).grid(row=i // 2, column=i % 2, sticky="w", padx=10, pady=3)

    # 3 ─ Pasta de saída
    tk.Label(frame, text="3.  Pasta onde salvar os arquivos", bg=_CINZA, fg=_AZUL,
             font=("Arial", 9, "bold"), anchor="w"
             ).grid(row=4, column=0, columnspan=2, sticky="w", padx=12, pady=(16, 0))
    tk.Entry(frame, textvariable=var_pasta, width=52, font=("Arial", 9),
             bg=_BRANCO, relief="solid", bd=1
             ).grid(row=5, column=0, padx=(12, 4), pady=(3, 0), sticky="ew")

    def escolher_pasta():
        p = filedialog.askdirectory(title="Escolha a pasta para salvar")
        if p:
            var_pasta.set(p)

    tk.Button(frame, text="📁 Selecionar", bg=_AZUL2, fg=_BRANCO,
              font=("Arial", 9, "bold"), relief="flat", cursor="hand2",
              command=escolher_pasta
              ).grid(row=5, column=1, padx=(0, 12), pady=(3, 0))

    # 4 ─ Opções avançadas (com padrões prontos para uso)
    adv = tk.Frame(frame, bg=_CINZA)
    adv.grid(row=6, column=0, columnspan=2, sticky="w", padx=12, pady=(16, 0))
    tk.Label(adv, text="Qualidade:", bg=_CINZA, fg="#555555",
             font=("Arial", 8)).grid(row=0, column=0, sticky="w")
    ttk.Combobox(adv, textvariable=var_modelo, width=12, state="readonly",
                 values=["tiny", "base", "small", "medium", "large-v3"]
                 ).grid(row=0, column=1, padx=(4, 16))
    tk.Label(adv, text="Idioma:", bg=_CINZA, fg="#555555",
             font=("Arial", 8)).grid(row=0, column=2, sticky="w")
    ttk.Combobox(adv, textvariable=var_idioma, width=8, state="readonly",
                 values=["pt", "en", "es", "fr", "auto"]
                 ).grid(row=0, column=3, padx=(4, 0))
    tk.Label(frame, text="Dica: 'large-v3' é o mais preciso. Sem placa de vídeo, pode demorar.",
             bg=_CINZA, fg="#888888", font=("Arial", 8)
             ).grid(row=7, column=0, columnspan=2, sticky="w", padx=12, pady=(4, 0))

    # Status + barra de progresso
    tk.Label(frame, textvariable=var_status, bg=_CINZA, fg="#1A5276",
             font=("Arial", 9, "bold"), anchor="w"
             ).grid(row=8, column=0, columnspan=2, sticky="w", padx=12, pady=(10, 2))

    estilo = ttk.Style()
    try:
        estilo.theme_use("default")
    except tk.TclError:
        pass
    estilo.configure("Audio.Horizontal.TProgressbar",
                     troughcolor="#D6DBDF", background=_AZUL2,
                     thickness=18, borderwidth=0)
    pbar = ttk.Progressbar(frame, style="Audio.Horizontal.TProgressbar",
                           mode="determinate", maximum=100)
    pbar.grid(row=9, column=0, columnspan=2, sticky="ew", padx=12, pady=(0, 8))

    # ── Botão de ação ────────────────────────────────────────────────────────
    tk.Frame(root, bg=_AZUL2, height=1).pack(fill="x")
    btn_frame = tk.Frame(root, bg=_AZUL)
    btn_frame.pack(fill="x")

    btn_acao = tk.Button(btn_frame, text="▶  Transcrever áudio",
                         bg=_AZUL2, fg=_BRANCO, font=("Arial", 10, "bold"),
                         relief="flat", cursor="hand2", padx=20, pady=8)
    btn_acao.pack(pady=10)

    def report(msg=None, pct=None, marquee=False):
        """Atualiza status e barra de progresso a partir da thread de trabalho."""
        def apply():
            if msg is not None:
                var_status.set(msg)
            if marquee:
                pbar.config(mode="indeterminate")
                pbar.start(14)
            else:
                pbar.stop()
                pbar.config(mode="determinate")
                if pct is not None:
                    pbar["value"] = pct
        root.after(0, apply)

    def reset_barra():
        pbar.stop()
        pbar.config(mode="determinate")
        pbar["value"] = 0
        var_status.set("")

    def transcrever_thread(audio, formatos, pasta, modelo, idioma):
        try:
            gerados = transcrever(audio, formatos, pasta, modelo,
                                  "" if idioma == "auto" else idioma, report)
            def sucesso():
                btn_acao.config(state="normal")
                reset_barra()
                root.withdraw()
                _gui_concluido(root, gerados)
            root.after(0, sucesso)
        except ImportError as e:
            det = str(e)
            def faltando():
                btn_acao.config(state="normal")
                reset_barra()
                messagebox.showerror(
                    "Biblioteca não instalada",
                    "Instale os requisitos uma única vez no terminal:\n\n"
                    "pip install whisperx python-docx\n\n"
                    f"Detalhe técnico: {det}")
            root.after(0, faltando)
        except Exception as e:
            traceback.print_exc()
            erro = str(e)
            def falhou():
                btn_acao.config(state="normal")
                reset_barra()
                messagebox.showerror("Erro", f"Erro durante a transcrição:\n\n{erro}")
            root.after(0, falhou)

    def iniciar():
        audio = var_audio.get().strip()
        pasta = var_pasta.get().strip()
        formatos = [chave for _, chave in _FORMATOS if fmt_vars[chave].get()]

        if not audio or not os.path.isfile(audio):
            messagebox.showerror("Erro", "Selecione um arquivo de áudio válido.")
            return
        if not formatos:
            messagebox.showerror("Erro", "Marque ao menos um formato de saída.")
            return
        if not pasta:
            messagebox.showerror("Erro", "Escolha a pasta onde salvar os arquivos.")
            return

        btn_acao.config(state="disabled")
        var_status.set("Iniciando...")
        threading.Thread(
            target=transcrever_thread,
            args=(audio, formatos, pasta, var_modelo.get(), var_idioma.get()),
            daemon=True,
        ).start()

    btn_acao.config(command=iniciar)

    # ── Rodapé ───────────────────────────────────────────────────────────────
    tk.Frame(root, bg=_AZUL2, height=1).pack(fill="x")
    foot = tk.Frame(root, bg="#152848")
    foot.pack(fill="x")
    tk.Label(foot, text="CIGD – Coordenadoria de Inteligência e Governança de Dados",
             bg="#152848", fg="#BDD7EE", font=("Arial", 8, "bold")
             ).pack(pady=(5, 1))
    tk.Label(foot,
             text="Coordenadora: Gabriela Leite – ramal 8184   |   Autor: Geraldo Neto – ramal 6404",
             bg="#152848", fg="#8CA9CC", font=("Arial", 8)
             ).pack(pady=(0, 5))

    root.mainloop()


if __name__ == "__main__":
    main()
