FROM bigcodebench/bigcodebench-evaluate@sha256:a3cd34ec3840a49d6b7afb240f4bdd47c350bc5991043fd0a91773830f7cd405
USER root
RUN python3 -m nltk.downloader -d /usr/local/share/nltk_data stopwords punkt words averaged_perceptron_tagger vader_lexicon \
    && python3 -m textblob.download_corpora
USER bigcodebenchuser
