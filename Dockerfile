FROM bigcodebench/bigcodebench-evaluate@sha256:a3cd34ec3840a49d6b7afb240f4bdd47c350bc5991043fd0a91773830f7cd405
USER root
# curl: Control Tower's bridged-tools readiness probe runs it in the sandbox.
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*
RUN python3 -m nltk.downloader -d /usr/local/share/nltk_data stopwords punkt words averaged_perceptron_tagger vader_lexicon \
    && python3 -m textblob.download_corpora
# The container stays root, so agent harnesses (Claude Code, Codex) can install their CLI with
# exec(user="root"); the scorer runs BigCodeBench's tests as the official image's bigcodebenchuser.
