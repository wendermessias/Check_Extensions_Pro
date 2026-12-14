import base64
import io
import math
import os
import re
import tempfile
from pathlib import Path

import imageio
import pyzipper
import streamlit as st
from moviepy.video.io.VideoFileClip import VideoFileClip
from PIL import Image, ImageOps, UnidentifiedImageError

st.set_page_config(page_title="Multi-Tool Pro Ultra", page_icon="🛠️", layout="wide")
st.markdown(
    """
    <style>
      div[data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
        color: #ce79ff !important;
      }
      div[data-testid="stTabs"] [data-baseweb="tab-highlight"] {
        background-color: #ad4af3 !important;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

DIR_TEMP = tempfile.gettempdir()
PASTA_PROJETO = Path(__file__).resolve().parent
ARQUIVO_ASSINATURA = PASTA_PROJETO / "assinatura padrao" / "assinatura-messias-dev.svg"
FORMATOS_IMAGEM = ["png", "jpg", "jpeg", "webp", "bmp", "tif", "tiff", "gif"]
FORMATOS_SAIDA = {
    "JPG": ("JPEG", "jpg"),
    "JPEG": ("JPEG", "jpeg"),
    "PNG": ("PNG", "png"),
    "WebP": ("WEBP", "webp"),
    "BMP": ("BMP", "bmp"),
    "TIFF": ("TIFF", "tiff"),
    "GIF": ("GIF", "gif"),
    "PDF (documento)": ("PDF", "pdf"),
}
EXTENSOES_VIDEO = ["avi", "mkv", "mov", "wmv", "flv", "webm", "mp4", "mpeg4"]


def nome_seguro(nome, fallback="arquivo"):
    """Retorna um nome simples, sem diretórios ou caracteres de controle."""
    nome = str(nome or "").replace("\\", "/").split("/")[-1]
    nome = re.sub(r"[\x00-\x1f<>:\"|?*]", "_", nome).strip(" .")
    return nome or fallback


def exibir_assinatura():
    if not ARQUIVO_ASSINATURA.is_file():
        st.caption("Assinatura visual não encontrada.")
        return

    assinatura = base64.b64encode(ARQUIVO_ASSINATURA.read_bytes()).decode("ascii")
    st.markdown(
        f"""
        <div style="width: 100%; margin: 2rem auto 1.25rem; padding: 0.75rem 0; text-align: center;">
          <img
            src="data:image/svg+xml;base64,{assinatura}"
            alt="Assinatura Messias.Dev"
            style="display: block; width: min(100%, 360px); height: auto; margin: 0 auto;"
          >
          <p style="margin: 0.4rem 0 0.2rem; color: var(--text-color); font-size: 0.9rem;">
            Código, proteção e confiança.
          </p>
          <a href="mailto:wendermessias.dev@gmail.com" style="color: #ffad0a; font-size: 0.9rem;">
            wendermessias.dev@gmail.com
          </a>
        </div>
        """,
        unsafe_allow_html=True,
    )


def nome_unico_zip(nome, nomes_usados):
    nome = nome_seguro(nome)
    raiz, extensao = os.path.splitext(nome)
    candidato = nome
    contador = 2
    while candidato.casefold() in nomes_usados:
        candidato = f"{raiz}_{contador}{extensao}"
        contador += 1
    nomes_usados.add(candidato.casefold())
    return candidato


def caminho_temporario(sufixo):
    arquivo = tempfile.NamedTemporaryFile(
        prefix="check_extensions_", suffix=sufixo, dir=DIR_TEMP, delete=False
    )
    arquivo.close()
    return arquivo.name


def carregar_renomeador_imagens():
    pasta_web = PASTA_PROJETO / "web"
    pagina = (pasta_web / "renomear-imagens.html").read_text(encoding="utf-8")
    estilos = (pasta_web / "renomear-imagens.css").read_text(encoding="utf-8")
    javascript = (pasta_web / "renomear-imagens.js").read_text(encoding="utf-8")
    biblioteca_zip = (pasta_web / "vendor" / "zip.min.js").read_text(encoding="utf-8")
    return (
        pagina.replace("/*__RENOMEADOR_CSS__*/", estilos)
        .replace("/*__ZIPJS__*/", biblioteca_zip)
        .replace("/*__RENOMEADOR_JS__*/", javascript)
    )


def remover_temporarios(*caminhos):
    for caminho in caminhos:
        if caminho and os.path.exists(caminho):
            try:
                os.remove(caminho)
            except OSError:
                st.warning("Não foi possível remover um arquivo temporário; verifique a pasta temporária do sistema.")


def imagem_valida(arquivo_bytes):
    try:
        arquivo_bytes.seek(0)
        with Image.open(arquivo_bytes) as img:
            img.verify()
        arquivo_bytes.seek(0)
        return True
    except (UnidentifiedImageError, OSError, ValueError):
        arquivo_bytes.seek(0)
        return False


def abrir_imagem_corrigida(arquivo):
    arquivo.seek(0)
    if not imagem_valida(arquivo):
        raise ValueError(f"O arquivo '{nome_seguro(arquivo.name)}' não é uma imagem válida ou está danificado.")
    arquivo.seek(0)
    try:
        with Image.open(arquivo) as imagem:
            formato = imagem.format
            dpi = imagem.info.get("dpi")
            quadros = getattr(imagem, "n_frames", 1)
            imagem = ImageOps.exif_transpose(imagem)
            copia = imagem.copy()
            copia.load()
            return formato, dpi, quadros, copia
    except (UnidentifiedImageError, OSError, ValueError) as erro:
        raise ValueError(f"Não foi possível ler '{nome_seguro(arquivo.name)}': {erro}") from erro


def imagem_para_rgb(imagem):
    """Converte para RGB e coloca transparência sobre fundo branco."""
    if imagem.mode in ("RGBA", "LA") or "transparency" in imagem.info:
        imagem_rgba = imagem.convert("RGBA")
        fundo = Image.new("RGB", imagem.size, "white")
        fundo.paste(imagem_rgba, mask=imagem_rgba.getchannel("A"))
        imagem_rgba.close()
        return fundo
    return imagem.convert("RGB")


def converter_imagem(arquivo, formato_saida):
    formato_origem, dpi, _, imagem = abrir_imagem_corrigida(arquivo)
    if formato_origem == formato_saida:
        arquivo.seek(0)
        dados = arquivo.read()
        imagem.close()
        return dados

    buffer_img = io.BytesIO()
    imagem_convertida = imagem
    try:
        opcoes = {"dpi": dpi if dpi else (72, 72)}
        if formato_saida in ("JPEG", "BMP"):
            imagem_convertida = imagem_para_rgb(imagem)
        if formato_saida == "JPEG":
            opcoes.update(quality=100, subsampling=0, optimize=True)
        elif formato_saida == "WEBP":
            opcoes.update(quality=100, lossless=True, method=6)
        imagem_convertida.save(buffer_img, format=formato_saida, **opcoes)
    finally:
        if imagem_convertida is not imagem:
            imagem_convertida.close()
        imagem.close()
    return buffer_img.getvalue()


def detectar_formato_imagem(arquivo):
    formato, _, quadros, imagem = abrir_imagem_corrigida(arquivo)
    imagem.close()
    return formato, quadros


def processar_zip_imagens(arquivos_carregados, senha, formato_saida, extensao_saida):
    buffer_zip = io.BytesIO()
    total = len(arquivos_carregados)
    barra = st.progress(0)
    nomes_usados = set()
    processadas = 0
    with pyzipper.AESZipFile(
        buffer_zip,
        "w",
        compression=pyzipper.ZIP_DEFLATED,
        encryption=pyzipper.WZ_AES,
    ) as zipf:
        zipf.setpassword(senha.encode("utf-8"))
        for i, arquivo in enumerate(arquivos_carregados):
            dados_imagem = converter_imagem(arquivo, formato_saida)
            base = os.path.splitext(nome_seguro(arquivo.name))[0] + f".{extensao_saida}"
            zipf.writestr(nome_unico_zip(base, nomes_usados), dados_imagem)
            processadas += 1
            barra.progress((i + 1) / total)
    if not processadas:
        raise ValueError("Nenhuma imagem válida foi encontrada para colocar no ZIP.")
    return buffer_zip.getvalue()


def processar_pdf(arquivos_carregados):
    lista_imagens = []
    for arquivo in arquivos_carregados:
        if imagem_valida(arquivo):
            _, _, _, imagem = abrir_imagem_corrigida(arquivo)
            lista_imagens.append(imagem_para_rgb(imagem))
            imagem.close()
    if not lista_imagens:
        raise ValueError("Nenhuma imagem válida foi encontrada para criar o PDF.")

    buffer_pdf = io.BytesIO()
    primeira, *demais = lista_imagens
    try:
        primeira.save(
            buffer_pdf,
            format="PDF",
            save_all=True,
            append_images=demais,
            resolution=100.0,
        )
        return buffer_pdf.getvalue()
    finally:
        for imagem in lista_imagens:
            imagem.close()


def converter_video_para_arquivo(arquivo_video, caminho_saida):
    extensao = os.path.splitext(nome_seguro(arquivo_video.name))[1].lower()
    caminho_entrada = caminho_temporario(extensao or ".mp4")
    try:
        arquivo_video.seek(0)
        with open(caminho_entrada, "wb") as destino:
            destino.write(arquivo_video.getbuffer())
        with VideoFileClip(caminho_entrada) as clip:
            clip.write_videofile(caminho_saida, codec="libx264", audio_codec="aac", logger=None)
    finally:
        remover_temporarios(caminho_entrada)


def processar_video_unico(arquivo_video):
    caminho_saida = caminho_temporario(".mp4")
    try:
        converter_video_para_arquivo(arquivo_video, caminho_saida)
        with open(caminho_saida, "rb") as convertido:
            return convertido.read()
    finally:
        remover_temporarios(caminho_saida)


def processar_zip_videos(videos_carregados, senha):
    buffer_zip = io.BytesIO()
    total = len(videos_carregados)
    barra = st.progress(0)
    nomes_usados = set()
    with pyzipper.AESZipFile(
        buffer_zip,
        "w",
        compression=pyzipper.ZIP_DEFLATED,
        encryption=pyzipper.WZ_AES,
    ) as zipf:
        zipf.setpassword(senha.encode("utf-8"))
        for i, video in enumerate(videos_carregados):
            st.text(f"Convertendo vídeo {i + 1} de {total}: {nome_seguro(video.name)}")
            caminho_saida = caminho_temporario(".mp4")
            try:
                converter_video_para_arquivo(video, caminho_saida)
                with open(caminho_saida, "rb") as convertido:
                    nome = os.path.splitext(nome_seguro(video.name))[0] + ".mp4"
                    zipf.writestr(nome_unico_zip(nome, nomes_usados), convertido.read())
            finally:
                remover_temporarios(caminho_saida)
            barra.progress((i + 1) / total)
    st.text("✅ Todos os vídeos foram convertidos e compactados!")
    return buffer_zip.getvalue()


def extrair_quadros_gif(arquivo_gif, intervalo=1):
    if intervalo < 1:
        raise ValueError("O intervalo deve ser de pelo menos 1 quadro.")
    quadros_jpg = []
    arquivo_gif.seek(0)
    leitor = imageio.get_reader(arquivo_gif, format="gif")
    try:
        for idx, quadro in enumerate(leitor):
            if idx % intervalo != 0:
                continue
            imagem = Image.fromarray(quadro).convert("RGB")
            buffer = io.BytesIO()
            imagem.save(buffer, format="JPEG", quality=100, subsampling=0)
            imagem.close()
            quadros_jpg.append((idx, buffer.getvalue()))
    finally:
        leitor.close()
    return quadros_jpg


def extrair_quadros_video(arquivo_video, intervalo_segundos=1):
    if intervalo_segundos < 1:
        raise ValueError("O intervalo deve ser de pelo menos 1 segundo.")
    quadros_jpg = []
    extensao = os.path.splitext(nome_seguro(arquivo_video.name))[1].lower()
    temp_vid = caminho_temporario(extensao or ".mp4")
    try:
        arquivo_video.seek(0)
        with open(temp_vid, "wb") as destino:
            destino.write(arquivo_video.getbuffer())
        with VideoFileClip(temp_vid) as clip:
            duracao = max(0.0, float(clip.duration or 0))
            for t in range(0, math.ceil(duracao), intervalo_segundos):
                quadro = clip.get_frame(t)
                imagem = Image.fromarray(quadro).convert("RGB")
                buffer = io.BytesIO()
                imagem.save(buffer, format="JPEG", quality=100, subsampling=0)
                imagem.close()
                quadros_jpg.append((t, buffer.getvalue()))
    finally:
        remover_temporarios(temp_vid)
    return quadros_jpg


def gerar_zip_quadros(quadros, senha, nome_base="quadro"):
    buffer_zip = io.BytesIO()
    base_segura = os.path.splitext(nome_seguro(nome_base, "quadro"))[0]
    with pyzipper.AESZipFile(
        buffer_zip,
        "w",
        compression=pyzipper.ZIP_DEFLATED,
        encryption=pyzipper.WZ_AES,
    ) as zipf:
        zipf.setpassword(senha.encode("utf-8"))
        for idx, dados in quadros:
            zipf.writestr(f"{base_segura}_{idx:04d}.jpg", dados)
    return buffer_zip.getvalue()


def aba_imagens():
    st.title("🖼️ Conversor de Imagens")
    st.markdown("Envie imagens, confira o formato detectado e escolha para qual formato deseja converter.")
    arquivos = st.file_uploader(
        "Arraste suas imagens aqui",
        type=FORMATOS_IMAGEM,
        accept_multiple_files=True,
        key="upload_imagens",
    )
    if arquivos:
        qtd = len(arquivos)
        formatos_detectados = []
        arquivos_validos = True
        st.markdown("**Formato de origem detectado nos arquivos:**")
        for arquivo in arquivos:
            try:
                formato_origem, numero_quadros = detectar_formato_imagem(arquivo)
                formatos_detectados.append((formato_origem, numero_quadros))
                st.write(f"{nome_seguro(arquivo.name)} — **{formato_origem}**")
            except ValueError as erro:
                arquivos_validos = False
                formatos_detectados.append((None, 0))
                st.error(str(erro))

        senha = ""
        bloquear = not arquivos_validos
        with st.sidebar:
            st.header("⚙️ Conversão de Imagens")
            formato_saida = st.selectbox(
                "Formato de saída — converter para:",
                list(FORMATOS_SAIDA),
                key="formato_saida",
            )
            tipo_saida, extensao_saida = FORMATOS_SAIDA[formato_saida]
            if any(numero_quadros > 1 for _, numero_quadros in formatos_detectados):
                st.warning("Arquivos animados ou com várias páginas serão convertidos usando apenas o primeiro quadro/página. Se mantiver o mesmo formato, o arquivo original será preservado.")
            if qtd > 1 and tipo_saida != "PDF":
                st.warning("🔒 Senha obrigatória para o ZIP.")
                senha = st.text_input("Senha do arquivo ZIP", type="password", key="senha_img")
                if not senha:
                    st.error("Defina uma senha.")
                    bloquear = True
            nome_sugerido = (
                os.path.splitext(nome_seguro(arquivos[0].name))[0]
                if qtd == 1
                else "meu_pacote_imagens"
            )
            nome_final = st.text_input("Nome do arquivo final", value=nome_sugerido, key="nome_img")
        formatos_origem = sorted(
            {formato for formato, _ in formatos_detectados if formato}
        )
        if formatos_origem:
            origem_resumida = ", ".join(formatos_origem)
            st.info(
                f"Formato de origem: {origem_resumida}\n"
                f"Formato de saída: {formato_saida}"
            )
        if st.button("🚀 Iniciar Processamento de Imagens", disabled=bloquear, key="btn_img"):
            try:
                with st.spinner("Processando imagens..."):
                    if tipo_saida == "PDF":
                        dados = processar_pdf(arquivos)
                        st.download_button(
                            "📥 Baixar PDF", dados, f"{nome_seguro(nome_final)}.pdf",
                            "application/pdf", key="dl_pdf",
                        )
                    elif qtd == 1:
                        origem, _, = formatos_detectados[0]
                        dados = converter_imagem(arquivos[0], tipo_saida)
                        if origem == tipo_saida:
                            st.info(
                                "O arquivo já está nesse formato; mantive o original sem recomprimir."
                            )
                        st.download_button(
                            f"📥 Baixar {formato_saida}", dados,
                            f"{nome_seguro(nome_final)}.{extensao_saida}",
                            "image/jpeg" if tipo_saida == "JPEG" else f"image/{extensao_saida}",
                            key="dl_imagem_convertida",
                        )
                    else:
                        dados = processar_zip_imagens(arquivos, senha, tipo_saida, extensao_saida)
                        st.download_button(
                            f"📥 Baixar ZIP com arquivos {formato_saida}", dados,
                            f"{nome_seguro(nome_final)}.zip",
                            "application/zip", key="dl_zip_img",
                        )
            except (ValueError, OSError, UnidentifiedImageError) as erro:
                st.error(str(erro))
            except Exception as erro:
                st.error(f"Falha ao processar as imagens: {erro}")


def aba_renomear_imagens():
    st.components.v1.html(carregar_renomeador_imagens(), height=780, scrolling=True)


def aba_videos():
    st.title("🎬 Conversor de Vídeos para MP4")
    st.markdown("Converta vídeos para MP4 com vídeo H.264 e áudio AAC.")
    arquivos_vid = st.file_uploader(
        "Arraste seus vídeos aqui",
        type=EXTENSOES_VIDEO,
        accept_multiple_files=True,
        key="upload_videos",
    )
    if arquivos_vid:
        qtd = len(arquivos_vid)
        senha_vid = ""
        bloquear_vid = False
        with st.sidebar:
            st.header("⚙️ Configurações de Vídeo")
            if qtd > 1:
                st.warning("🔒 Senha obrigatória para o ZIP de vídeos.")
                senha_vid = st.text_input("Senha para o ZIP de vídeos", type="password", key="senha_vid")
                if not senha_vid:
                    st.error("Defina uma senha.")
                    bloquear_vid = True
            nome_sugerido = (
                os.path.splitext(nome_seguro(arquivos_vid[0].name))[0]
                if qtd == 1
                else "meu_pacote_videos"
            )
            nome_final_vid = st.text_input("Nome do arquivo final", value=nome_sugerido, key="nome_vid")
        if st.button("🚀 Iniciar Conversão de Vídeos", disabled=bloquear_vid, key="btn_vid"):
            try:
                with st.spinner("Processando vídeos... Arquivos grandes podem levar tempo."):
                    if qtd == 1:
                        dados = processar_video_unico(arquivos_vid[0])
                        st.success("✅ Conversão concluída!")
                        st.download_button(
                            "📥 Baixar MP4", dados, f"{nome_seguro(nome_final_vid)}.mp4",
                            "video/mp4", key="dl_mp4",
                        )
                    else:
                        dados = processar_zip_videos(arquivos_vid, senha_vid)
                        st.download_button(
                            "📥 Baixar ZIP de Vídeos", dados, f"{nome_seguro(nome_final_vid)}.zip",
                            "application/zip", key="dl_zip_vid",
                        )
            except Exception as erro:
                st.error(f"❌ Falha ao converter os vídeos: {erro}")


def aba_quadros():
    st.title("📸 Extrair Quadros para JPG")
    st.markdown("Transforme GIFs ou vídeos em imagens JPG.")
    tipo_arquivo = st.radio(
        "Tipo de Arquivo", ["GIF (.gif)", "Vídeo (.mp4, .avi, .mkv, ...)"], key="tipo_quadro"
    )
    extensoes = ["gif"] if "GIF" in tipo_arquivo else EXTENSOES_VIDEO
    arquivo = st.file_uploader(
        "Faça o upload", type=extensoes, accept_multiple_files=False, key="upload_quadros"
    )
    if arquivo:
        with st.sidebar:
            st.header("⚙️ Configurações de Extração")
            if "GIF" in tipo_arquivo:
                intervalo = st.slider("Extrair a cada quantos quadros?", 1, 10, 1, key="intervalo_gif")
            else:
                intervalo = st.slider("Extrair a cada quantos segundos?", 1, 30, 1, key="intervalo_vid")
            modo = st.radio(
                "Modo de Download", ["Último quadro apenas", "Todos os quadros em ZIP"], key="modo_quadro"
            )
            senha_quadros = ""
            bloquear_q = False
            if modo == "Todos os quadros em ZIP":
                st.warning("🔒 Senha obrigatória para o ZIP.")
                senha_quadros = st.text_input("Senha do ZIP", type="password", key="senha_q")
                if not senha_quadros:
                    st.error("Defina uma senha.")
                    bloquear_q = True
            nome_base = st.text_input(
                "Nome base dos arquivos",
                value=os.path.splitext(nome_seguro(arquivo.name))[0],
                key="nome_quadro",
            )
        if st.button("🚀 Extrair Quadros", disabled=bloquear_q, key="btn_quadro"):
            try:
                with st.spinner("Extraindo quadros..."):
                    if "GIF" in tipo_arquivo:
                        quadros = extrair_quadros_gif(arquivo, intervalo)
                    else:
                        quadros = extrair_quadros_video(arquivo, intervalo)
                if not quadros:
                    st.warning("Nenhum quadro foi encontrado.")
                    return
                st.success(f"✅ {len(quadros)} quadro(s) extraído(s)!")
                base_segura = os.path.splitext(nome_seguro(nome_base, "quadro"))[0]
                if modo == "Último quadro apenas":
                    idx, dados = quadros[-1]
                    st.download_button(
                        "📥 Baixar Último Quadro (JPG)", dados,
                        f"{base_segura}_quadro_{idx}.jpg", "image/jpeg", key="dl_quadro",
                    )
                else:
                    dados = gerar_zip_quadros(quadros, senha_quadros, base_segura)
                    st.download_button(
                        "📥 Baixar ZIP com Todos os Quadros", dados,
                        f"{base_segura}_quadros.zip", "application/zip", key="dl_zip_quadro",
                    )
            except Exception as erro:
                st.error(f"❌ Erro no processamento: {erro}")


st.title("🛠️ Check Extensions Pro")
aba_imagens_ui, aba_renomear_ui, aba_videos_ui, aba_quadros_ui = st.tabs(
    ["🖼️ Imagens", "🏷️ Renomear Imagens", "🎬 Vídeos para MP4", "📸 Extrair Quadros"],
    on_change="rerun",
    key="ferramenta_ativa",
)

if aba_imagens_ui.open:
    with aba_imagens_ui:
        aba_imagens()
if aba_renomear_ui.open:
    with aba_renomear_ui:
        aba_renomear_imagens()
if aba_videos_ui.open:
    with aba_videos_ui:
        aba_videos()
if aba_quadros_ui.open:
    with aba_quadros_ui:
        aba_quadros()

st.sidebar.divider()
st.sidebar.caption("Foco em qualidade e processamento local à sessão do aplicativo.")
exibir_assinatura()
