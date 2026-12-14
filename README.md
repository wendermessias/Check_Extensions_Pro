# Check Extensions Pro

Aplicativo Streamlit para conversão de imagens, criação de PDF, conversão de vídeos para MP4 e extração de quadros de GIFs e vídeos.

## Recursos

- Identifica o formato real de cada imagem enviada e permite escolher JPG/JPEG, PNG, WebP, BMP, TIFF, GIF ou PDF como saída.
- Converte PNG, JPG/JPEG, WebP, BMP, TIFF e GIF; arquivos que já estão no formato de destino são preservados sem recompressão.
- Em lotes, entrega um ZIP protegido por senha com todos os arquivos no formato escolhido.
- Reúne várias imagens em um PDF, corrigindo a orientação indicada pelos metadados EXIF.
- Renomeia várias imagens no próprio navegador, mostra a prévia dos nomes com sequência fixa de três dígitos e preserva a extensão original; os arquivos não são enviados ao Streamlit e o lote é baixado em ZIP AES-256 protegido por senha.
- Cria ZIPs AES criptografados para lotes de conversão de imagens, vídeos ou quadros processados no servidor. A senha é necessária para esses lotes.
- Converte vídeos para MP4 com vídeo H.264 e áudio AAC.
- Extrai quadros de GIFs por intervalo de quadros e de vídeos por intervalo de segundos.
- A aba de renomeação usa `web/vendor/zip.min.js` (zip.js 2.8.15) localmente no navegador. As outras ferramentas recebem seus arquivos na memória da sessão do Streamlit; vídeos também são escritos temporariamente no diretório temporário do sistema durante a conversão. Os arquivos temporários de vídeo são removidos ao final do processamento normal.

## Requisitos

- Python 3.10 ou superior
- FFmpeg instalado e disponível no sistema

No Windows, instale o FFmpeg e inclua `ffmpeg` no `PATH`. Em ambientes Linux compatíveis com o arquivo `packages.txt`, a dependência de sistema está listada ali.

## Instalação e execução

Na pasta do projeto, crie e ative um ambiente virtual e execute:

```bash
python -m pip install -r requirements.txt
streamlit run Check_Extensions_Pro.py
```

O limite padrão do Streamlit é de 200 MB por arquivo. Para alterá-lo, ajuste `server.maxUploadSize` em `.streamlit/config.toml`; o limite efetivo também depende da memória e das restrições do serviço onde o app estiver hospedado.

## Observações de qualidade

- A conversão para JPG usa qualidade 100 e subsampling 4:4:4, mas JPEG continua sendo um formato com perdas.
- As conversões para WebP usam codificação sem perdas. Ao converter uma imagem com transparência para JPG ou BMP, o fundo transparente vira branco.
- GIFs animados e imagens com várias páginas são reduzidos ao primeiro quadro/página ao converter para outro formato ou para PDF; manter o mesmo formato preserva o arquivo original.
- A orientação EXIF é aplicada quando uma imagem é convertida ou inserida no PDF. Arquivos JPEG que já são válidos são preservados como estão.
- HEIC não é oferecido porque não há decodificador HEIC configurado neste projeto.
- Vídeos podem precisar de bastante memória, espaço temporário e tempo de processamento. Arquivos muito grandes podem exceder os recursos do ambiente.

Assinatura visual usada no rodapé da área principal: `assinatura padrao/assinatura-messias-dev.svg` (sem painel de fundo).
