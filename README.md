# Assistente de Estudos — Windows

Assistente que responde questões de concurso/estudo usando os modelos **Gemini** do Google. Funciona por atalho de teclado: captura o texto da tela via OCR local ou lê o que você copiou com `Ctrl+C`, consulta o Gemini e exibe a resposta em um painel flutuante no segundo monitor (ou no único, se houver só um).

> O texto copiado e o extraído por OCR são enviados ao Google **somente** ao acionar o atalho — sem envio contínuo.

---

## Pré-requisitos

- Windows 10/11
- Python 3.10 ou superior (com Tkinter, já incluído no instalador oficial)
- [Pillow](https://pypi.org/project/Pillow/) — para captura de tela via `Ctrl+Alt+T`
- [python-dotenv](https://pypi.org/project/python-dotenv/) — para carregar a chave do `.env`
- Chave de API do Google Gemini (plano Free; não requer faturamento ativo)

---

## Instalação

### 1. Clone o repositório

```bash
git clone https://github.com/seu-usuario/assistente-estudos.git
cd assistente-estudos
```

### 2. Instale as dependências

```bash
python -m pip install -r requirements.txt
```

### 3. Configure a chave de API

Copie o arquivo de exemplo e preencha com sua chave:

```bash
copy .env.example .env
```

Abra o `.env` e substitua o placeholder pela sua chave real:

```env
GEMINI_API_KEY=AIzaSy...
```

> Para obter uma chave gratuita: https://aistudio.google.com/app/apikey  
> Crie um projeto no plano Free — não é necessário ativar faturamento.

---

## Como iniciar

| Método | Como usar |
|--------|-----------|
| **Windows (recomendado)** | Duplo clique em `iniciar_assistente.vbs` |
| **Terminal** | `python assistente_estudos.py` |

O ícone não aparece na barra de tarefas; o script roda em segundo plano. O painel de respostas abre automaticamente ao usar o primeiro atalho.

---

## Atalhos de teclado

| Atalho | Ação |
|--------|------|
| `Ctrl+Alt+T` | Captura o monitor principal com OCR local e consulta o Gemini |
| `Ctrl+Alt+G` | Envia ao Gemini o texto copiado com `Ctrl+C` |
| `Ctrl+Alt+S` | Interrompe a consulta em andamento |
| `Ctrl+Alt+Q` | Encerra o assistente e libera os atalhos |

> **Ctrl+Alt+T** extrai o texto via OCR nativo do Windows (PT-BR) — a imagem fica apenas em memória e **não é enviada** ao Google.

---

## Como funciona

```
Ctrl+Alt+T                        Ctrl+Alt+G
     │                                 │
     ▼                                 ▼
Captura monitor principal        Lê área de transferência
     │                                 │
     ▼                                 │
OCR nativo Windows (PT-BR)            │
     │                                 │
     └──────────────┬──────────────────┘
                    ▼
         Consulta modelos Gemini (gratuitos)
         Tenta Flash-Lite → Flash → Pro
         Reutiliza o modelo que respondeu
                    │
                    ▼
         Painel flutuante no segundo monitor
         RESPOSTA CORRETA: <alternativa>
         <explicação didática>
```

A lista de modelos disponíveis é descoberta automaticamente uma vez por sessão. Se um modelo falhar por cota ou timeout, o próximo é tentado automaticamente.

---

## Avisos

- O arquivo `.env` contém sua chave — **nunca o compartilhe ou suba para o GitHub**.
- O `.gitignore` já exclui `.env` de commits acidentais.
- No plano Free, o Google pode usar os dados para melhorar seus modelos.
- O Gemini pode errar: sempre confira a explicação com seu material de estudo.
- Gráficos, fórmulas e figuras podem não ser reconhecidos corretamente pelo OCR.
- Cotas gratuitas podem mudar: https://ai.google.dev/gemini-api/docs/pricing

---

## Testes

```bash
python -m unittest test_modelos.py
```

---

## Referências

- [API do Gemini](https://ai.google.dev/api/generate-content)
- [Preços e cotas](https://ai.google.dev/gemini-api/docs/pricing)
- [Obter chave de API](https://aistudio.google.com/app/apikey)
