# Origem e condições dos dados

`sample.csv` é uma adaptação da base **Modified Cars 1k dataset for SimViz**, de **Guillermo Jimenez-Diaz**, versão 1, publicada em 11/03/2025 no Zenodo. DOI: [10.5281/zenodo.15006920](https://doi.org/10.5281/zenodo.15006920). [Registro e arquivo](https://zenodo.org/records/15006920).

Licença **Creative Commons Attribution 4.0 International — CC BY 4.0**, confirmada no campo `metadata.license.id` da [API do registro](https://zenodo.org/api/records/15006920) e no [portal institucional UCM](https://produccioncientifica.ucm.es/documentos/67e1158f7bcb023de59b2001). [Termos da licença](https://creativecommons.org/licenses/by/4.0/). Mantenha atribuição, link à licença e indicação de adaptações ao redistribuir. Não há endosso dos autores ao presente modelo.

A base curada deriva de [Used Cars Dataset, Tom, Zenodo 10457828](https://zenodo.org/records/10457828), também declarado CC BY 4.0 no registro. O JSON de origem referencia ainda a [base de carros usados no Kaggle](https://www.kaggle.com/datasets/austinreese/craigslist-carstrucks-data). A distribuição utilizada aqui é a amostra curada do Zenodo, não uma coleta nova de anúncios.

Transformações deste projeto: seleção de dez campos; descarte de registros fora de 1950–2025/US$500–200000, campos obrigatórios ausentes e duplicatas exatas dos campos selecionados, exceto ID; conversão JSON→CSV. Foram recebidos 1000 registros e preservados 976. O arquivo original é guardado somente em `data/`, ignorado. `provenance.json` registra URL, MD5, SHA-256, campos e contagens. `prepare.py` reproduz o preparo e recusa arquivo cujo MD5 difira do publicado.

São anúncios dos EUA, em USD, sem datas individuais de anúncio ou quilometragem na amostra. Publicação em 2025 não significa que todos os preços tenham sido coletados em 2025. Não são preços brasileiros, atuais ou de transações verificadas. Campos de contato, localização precisa e descrições livres de anunciantes não foram incluídos.

Somente o material derivado dos dados está sob a licença citada; a licença não é uma atribuição de autoria do código aos criadores da base.
