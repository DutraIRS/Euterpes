# Primeiros passos

O Euterpes é um aplicativo de desktop em estágio inicial. Atualmente, ele é executado em um ambiente Python; ainda não há instalador público estável. Salve seu trabalho com frequência e mantenha uma cópia de segurança dos arquivos de partitura.

## Requisitos

- Windows 10 ou posterior, 64 bits.
- Python 3.12 ou posterior.
- Um dispositivo de saída de áudio para reprodução.
- LilyPond 2.24 ou posterior é opcional e só é necessário para gravação/visualização com LilyPond. Tenha cautela com arquivos de partitura de fontes não confiáveis: arquivos LilyPond podem conter expressões Scheme executáveis.

## Executar a partir do código-fonte

Em uma cópia do repositório, crie um ambiente e instale os requisitos declarados:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
.venv\Scripts\python -m euterpes
```

Para executar o conjunto de testes, use `.venv\Scripts\python -m pytest`. Os comandos de lint, formatação e verificação de tipos para desenvolvedores estão em [configuração de desenvolvimento](development.md).

## Abrir e editar uma partitura

Abra um arquivo `.ly` usando o comando Open do aplicativo ou comece pela partitura de boas-vindas incluída. O editor de texto é a fonte oficial: a visualização da partitura é gerada a partir desse texto. Edite o código-fonte; construções LilyPond não compatíveis talvez não apareçam corretamente na visualização ao vivo. Consulte [Texto da partitura](score-text.md).

Use a barra de transporte para reproduzir, pausar e percorrer a partitura. Use os controles do metrônomo para definir ou marcar um andamento. O backend de áudio depende do dispositivo disponível no sistema; se não houver som, primeiro confira o dispositivo de saída selecionado no Windows e o volume do aplicativo.

## Limitações atuais

O Euterpes está em pré-alfa. A compatibilidade se limita ao subconjunto documentado do analisador. Conversão OCR/OMR, edição completa da linguagem LilyPond, reconhecimento de altura por microfone e um modo de prática guiada estão no roteiro, não são promessas desta versão. A visualização ao vivo da partitura não substitui a gravação de qualidade editorial do LilyPond.
