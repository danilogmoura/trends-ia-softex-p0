# Imagem mínima do portal (UC-008): o servidor não compila Dockerfile — build local,
# depois `docker save` e upload. Regras: imagem ≤ 1024 MB, nenhuma credencial dentro dela.
FROM python:3.14-slim

WORKDIR /app

# Só as dependências fixadas; sem cache de pip para a imagem ficar menor.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# O pacote é plano: copiar o diretório inteiro já traz config, contrato, análise e servidor.
COPY analisador_rotulos/ ./analisador_rotulos/

ENV PYTHONUNBUFFERED=1

# A porta pública nunca é fixada: o portal mapeia esta porta interna numa externa aleatória.
EXPOSE 8080

CMD ["python", "-m", "analisador_rotulos.servidor"]
