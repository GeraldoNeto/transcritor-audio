# 🎙️ Transcritor de Áudio

Programa simples, com interface gráfica, para **converter áudio em texto** usando
[WhisperX](https://github.com/m-bain/whisperX). Roda **100% localmente** — sem custo
por minuto, sem limite de tempo e sem enviar seus áudios para a internet.

A transcrição pode ser exportada em vários formatos: **TXT, SRT, VTT, DOCX, JSON e TSV**.

---

## ✨ Recursos

- Interface intuitiva (não precisa saber programar).
- Seleção do arquivo de áudio, dos formatos de saída e da pasta de destino.
- Barra de progresso acompanhando cada etapa.
- Alinhamento de tempos preciso (legendas SRT/VTT).
- Suporte a vários idiomas (padrão: Português).
- Documento Word (.docx) com marcação de tempo por fala.

---

## 📋 Pré-requisitos

| Requisito | Observação |
|---|---|
| **Python 3.11** | O WhisperX/PyTorch ainda não suporta versões muito novas (3.13/3.14). [Baixar 3.11](https://www.python.org/downloads/release/python-3119/) (marque *Add to PATH*). |
| **FFmpeg** | Necessário para ler mp3, m4a, etc. No Windows: `winget install Gyan.FFmpeg` |

---

## 🚀 Instalação (uma única vez)

1. Baixe este projeto (botão verde **Code → Download ZIP**) e extraia a pasta.
2. Instale o FFmpeg (abra o PowerShell):
   ```powershell
   winget install Gyan.FFmpeg
   ```
   Feche e reabra o terminal depois de instalar.
3. Dê **dois cliques em `setup.bat`**. Ele cria o ambiente e baixa as dependências
   (~2 GB do PyTorch — pode demorar na primeira vez).

---

## ▶️ Como usar

Dê **dois cliques em `Transcritor de Audio.bat`**. Na janela:

1. **Selecione** o arquivo de áudio.
2. Marque os **formatos** de saída (TXT, SRT, DOCX, …).
3. Escolha a **pasta** onde salvar.
4. Clique em **▶ Transcrever áudio** e aguarde a barra de progresso.

> 💡 **Dica de velocidade:** sem placa de vídeo NVIDIA, a transcrição roda na CPU.
> Comece com a qualidade **`medium`** ou **`small`** (mais rápido). Use **`large-v3`**
> só quando precisar do máximo de precisão e puder esperar mais.
> Na primeira transcrição, o modelo de IA é baixado automaticamente (precisa de internet, só uma vez).

---

## 🛠️ Instalação manual (alternativa ao `setup.bat`)

```powershell
py -3.11 -m venv .venv_audio
.\.venv_audio\Scripts\Activate.ps1
pip install -r requirements.txt
python audio_text.py
```

---

## ❓ Problemas comuns

- **`No module named 'whisperx'`** → você rodou com o Python errado. Use o `.bat`
  ou ative o ambiente: `.\.venv_audio\Scripts\Activate.ps1`.
- **A janela abre e fecha sozinha** → o ambiente `.venv_audio` não existe ainda;
  rode o `setup.bat` primeiro.
- **Erro ao abrir o áudio** → o FFmpeg não está instalado ou o terminal não foi reaberto.

---

## 📄 Licença

MIT — uso livre.
