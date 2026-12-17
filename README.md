# DS4 Studio

[![Testes](https://github.com/Miguel156/ds4-studio/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Miguel156/ds4-studio/actions/workflows/tests.yml)
[![Versão](https://img.shields.io/github/v/release/Miguel156/ds4-studio?display_name=tag&style=flat-square)](https://github.com/Miguel156/ds4-studio/releases/latest)
[![Licença: MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-3fb950?style=flat-square)](LICENSE)
[![Windows 10 e 11](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?style=flat-square&logo=windows&logoColor=white)](#requisitos)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)](#desenvolvimento)
[![Fork de ds4-tools](https://img.shields.io/badge/fork-de%20dualshock--tools%2Fds4--tools-6f42c1?style=flat-square)](https://github.com/dualshock-tools/ds4-tools)

**Feedback ao vivo do DualShock 4, zona morta e curva em software, controle virtual Xbox 360 e backup seguro da memória do controle — em uma interface local no Windows.**

**Português (Brasil)** | [English](README.en.md)

![Visão geral do DS4 Studio: resumo do dispositivo, feedback ao vivo dos dois analógicos e ajustes manuais](docs/screenshots/02-topo.png)

## Em resumo

| | |
| --- | --- |
| **Versão** | 1.0.0 |
| **Plataforma** | Windows 10 e 11 (x64) |
| **Controle** | DualShock 4 v1/v2 por USB (`054C:05C4` e `054C:09CC`) |
| **Driver** | HID padrão do Windows (`HidUsb`); sem Zadig e sem troca de driver |
| **Interface** | Python 3.11+ (`aiohttp`) + página web local em janela do Chrome ou Edge |
| **Saída de jogo** | Opcional: controle virtual Xbox 360 via ViGEmBus/vgamepad (XInput) |
| **Memória do controle** | Status NVS, backup do flash mirror (2048 bytes) e gravação permanente com backup automático |
| **Idioma da interface** | Português (Brasil) |
| **Licença** | MIT |

O **DS4 Studio** transforma os comandos de baixo nível documentados pelo projeto
[ds4-tools](https://github.com/dualshock-tools/ds4-tools) em um aplicativo local:
lê o controle a aproximadamente 250 Hz, mostra o que está acontecendo com cada
eixo em tempo real e permite ajustar manualmente zona morta radial, curva de
resposta, centro e faixa dos analógicos. Nada fica em servidor remoto: o app
escuta apenas em `127.0.0.1` e todos os dados ficam no seu PC.

Este repositório é um **fork de [dualshock-tools/ds4-tools](https://github.com/dualshock-tools/ds4-tools)**.
O projeto original do **the_al** continua sendo a referência para protocolo e
scripts; os arquivos originais estão preservados em [`upstream/ds4-tools/`](upstream/ds4-tools/).
A interface, o servidor local e a camada de processamento são novos.

## O ponto mais importante: firmware × software

**O firmware do DualShock 4 não aceita definir zona morta nem curva de resposta.**
Os mantenedores do projeto original confirmaram que o site só pode fazer o que o
firmware permite (issues [#15](https://github.com/dualshock-tools/dualshock-tools.github.io/issues/15),
[#100](https://github.com/dualshock-tools/dualshock-tools.github.io/issues/100),
[#129](https://github.com/dualshock-tools/dualshock-tools.github.io/issues/129) e
[#217](https://github.com/dualshock-tools/dualshock-tools.github.io/issues/217)).
Por isso, o DS4 Studio foi desenhado em duas camadas:

| Camada | O que faz | Onde fica |
| --- | --- | --- |
| **Software** (zona morta, curva, centro e faixa manuais) | Aplica os ajustes ao feedback e ao **controle virtual Xbox 360**. É a única forma de ter zona morta/curva personalizada no DS4. | PC, em `data/config.json` |
| **Firmware** (calibração de fábrica) | Recalibra centro e faixa do controle pelos comandos de amostragem usados pelo `ds4-tools`/site. Não aceita valores numéricos arbitrários. | Memória do controle; temporária até salvar permanentemente |

O backup é uma leitura do espelho de memória (2048 bytes). Ele é uma salvaguarda
e um registro de auditoria; o firmware do DS4 não oferece restauração arbitrária
desse espelho.

## Recursos

- **Feedback ao vivo** — dois gráficos circulares em `canvas` com posição bruta
  (laranja), calibrada (ciano) e saída final (verde), círculo tracejado da zona
  morta, leituras numéricas X/Y, magnitude, barras de L2/R2 e mapa de todos os
  botões. Atualização suave a cerca de 30 Hz via WebSocket.
- **Zona morta radial** — slider de 0 a 50% com reescala que preserva o curso
  completo até o limite; cada analógico tem o seu valor.
- **Curva de resposta** — expoente de 0,5 a 4,0 para ajustar a sensibilidade
  perto do centro sem perder o fim de curso.
- **Centro e faixa em software** — valores brutos 0–255 por eixo, com
  **Usar centro atual** (média recente do repouso) e **Usar faixa observada**
  (extremos registrados desde a conexão). Validação de faixa e botão de
  redefinir.
- **Salvamento automático** — cada alteração é salva imediatamente em
  `data/config.json`, com indicador Salvando/Salvo e reversão em caso de erro
  de validação.
- **Controle virtual Xbox 360** — opcional, via ViGEmBus/vgamepad. Aplica a
  zona morta, a curva e o centro em software e entrega os eixos processados
  por XInput aos jogos.
- **Calibração no firmware** — passos manuais para centro (coleta, amostras,
  gravar) e faixa (coleta, girar, gravar), com contagem de amostras, tempo,
  progresso de movimento e bloqueio de gravação sem movimento suficiente.
- **Memória e segurança** — consulta de NVS, backup do flash mirror para JSON
  com SHA-256, backup automático antes de salvar permanentemente, confirmação
  para gravações e reinício, e bloqueio de comandos de firmware em clones.
- **Interface em português** — guia rápido em cinco passos, diálogos de
  confirmação próprios, toasts, log de eventos, layout responsivo e suporte a
  teclado (`S` e `W` durante a coleta de centro, abas com setas).
- **Privacidade** — servidor apenas local, sem telemetria e sem chamadas de
  rede externas.
- **Qualidade** — 42 testes automatizados com `pytest` e workflow de CI no
  GitHub Actions para Windows.

## Screenshots

| Calibração no controle e memória | Guia rápido |
| :---: | :---: |
| ![Calibração de centro, faixa e memória, com backups e status NVS](docs/screenshots/03-calibracao-memoria.png) | ![Modal Como usar com cinco passos](docs/screenshots/04-como-usar.png) |

Mais telas estão em [`docs/screenshots/`](docs/screenshots/), incluindo a página
completa (`01-visao-geral.png`).

## Requisitos

- Windows 10 ou 11 (x64).
- Um DualShock 4 v1 ou v2 original, conectado por **cabo USB com dados**
  (cabos somente de carga não funcionam).
- Python 3.11 ou mais recente (testado em Python 3.14).
- Google Chrome ou Microsoft Edge para a janela do app. Se nenhum dos dois
  estiver disponível, o launcher abre no navegador padrão.
- Opcional: [ViGEmBus](https://github.com/nefarius/ViGEmBus/releases) para o
  controle virtual Xbox 360. O app não instala drivers; se o ViGEmBus já
  estiver em execução na máquina, o controle virtual funciona sem privilégios
  de administrador.
- Não é necessário instalar Zadig nem trocar o driver do controle.

## Instalação

```powershell
git clone https://github.com/Miguel156/ds4-studio.git
cd ds4-studio

# Crie o ambiente virtual (use "python" se o "py" não estiver disponível)
py -3 -m venv .venv

# Instale as dependências
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Depois, dê dois cliques em **`DS4 Studio.cmd`** na pasta do projeto. Para abrir
sem o `.cmd`, use:

```powershell
.\.venv\Scripts\python.exe launch.py
```

O `launch.py` inicia o servidor local em segundo plano (se ainda não estiver
rodando), espera a saúde do servidor em `http://127.0.0.1:8765/` e abre uma
janela no modo app do Chrome ou do Edge. Se já houver uma instância, ele apenas
abre uma nova janela.

Para criar um atalho: clique com o botão direito em `DS4 Studio.cmd` →
**Enviar para → Área de trabalho (criar atalho)**. Se preferir apontar direto
para o Python sem janela de console, use como destino
`.venv\Scripts\pythonw.exe` e `launch.py` como argumento, com a pasta do projeto
em **Iniciar em**.

## Como usar

1. **Conecte o controle por USB.** O topo passa a mostrar o modelo, VID:PID,
   firmware, placa, original/clone e o estado NVS.
2. **Olhe o feedback ao vivo.** Os pontos mostram o sinal bruto, o calibrado
   pelos seus valores manuais e a saída final. O círculo laranja tracejado é a
   zona morta radial.
3. **Ajuste o analógico** na coluna **Ajustes manuais**, nas abas Esquerdo e
   Direito:
   - comece a zona morta entre 4% e 8%;
   - se o repouso estiver deslocado, solte o analógico na posição física que
     você considera centro, segure o controle naturalmente e clique em
     **Usar centro atual**;
   - se o curso estiver curto ou assimétrico, mova o analógico por todo o
     curso e clique em **Usar faixa observada**;
   - use **Curva de resposta** para mais precisão perto do centro;
   - **Redefinir analógico** desfaz apenas aquele stick; **Redefinir tudo**
     volta aos valores padrão.
   Os ajustes são salvos automaticamente e atualizam o preview na hora.
4. **Para jogar com o sinal ajustado**, ative **Controle virtual Xbox 360**
   (ViGEmBus). O controle físico continua conectado e o controle virtual
   aparece como um Xbox 360 via XInput. Desligue o switch ao terminar.
5. **Opcional — calibrar no firmware:**
   - **Centro:** clique em **Iniciar coleta de centro**, solte os dois
     analógicos no repouso desejado, clique em **Capturar amostra** (ou `S`)
     uma ou mais vezes e depois em **Gravar centro** (ou `W`).
   - **Faixa:** clique em **Iniciar coleta de faixa**, gire os dois analógicos
     lentamente por todo o curso (o servidor exige pelo menos 3 s e movimento
     mínimo em X e Y dos dois sticks) e clique em **Gravar faixa no controle**.
   - Teste o resultado. Se estiver bom, clique em **Salvar permanentemente no
     controle**: o app cria um backup automático de 2048 bytes antes de gravar,
     pede confirmação e não desconecta o cabo. **Reiniciar controle** descarta
     alterações temporárias.

### Detalhes de segurança da calibração

- Os comandos de gravação de firmware só são habilitados para controles
  originais e com a calibração em andamento; clones continuam podendo usar
  zona morta/curva em software.
- O salvamento permanente exige pelo menos uma calibração armazenada na
  sessão e sempre lê a memória antes de gravar.
- Os backups ficam em `data/backups/` como JSON com `sha256` e `data_hex`
  (2048 bytes em hexadecimal) e podem ser baixados pela própria interface.
- **Atenção:** como alerta o projeto original, gravações de firmware podem
  deixar o controle inutilizável em casos raros. Use por sua conta e risco e
  não desconecte o cabo durante o salvamento.
- A restauração automática do backup no controle não é suportada pelo
  firmware; o backup serve como registro e para conferência.

## Controle virtual Xbox 360

Com o controle virtual ativo, o DS4 Studio envia ao XInput os eixos já
processados (zona morta, curva e centro em software), gatilhos analógicos e os
botões mapeados:

| DualShock 4 | Xbox 360 |
| --- | --- |
| X / círculo / quadrado / triângulo | A / B / X / Y |
| L1 / R1 | LB / RB |
| L3 / R3 | clique dos analógicos |
| Share / Options / PS | Back / Start / Guide |
| D-pad e L2/R2 | D-pad e gatilhos analógicos |

Touchpad e IMU não são encaminhados. O controle físico continua visível para o
Windows; alguns jogos e launchers podem detectar os dois controles. Nesse caso,
desative o controle físico no jogo ou use uma ferramenta de ocultação de HID,
como o HidHide, antes de reclamar de entrada duplicada.

## Dados e privacidade

O app escuta somente em `127.0.0.1:8765` e não faz chamadas de rede externas.
Os arquivos de tempo de execução ficam em `data/`:

- `data/config.json`: zona morta, curva, centro e faixa em software;
- `data/backups/`: backups do flash mirror;
- `data/logs/`: logs do servidor e do launcher.

Esses arquivos são ignorados pelo Git. O firmware do controle não guarda os
valores de zona morta/curva; eles existem apenas nessa configuração local e na
saída do controle virtual.

## Limitações e compatibilidade

- Suporte a **DualShock 4 v1/v2 por USB**; não há suporte a DualSense, PS5 ou
  Bluetooth nesta versão.
- A zona morta e a curva são **software**. Sem ativar o controle virtual, elas
  não alteram o que outros programas recebem do controle físico.
- A calibração de firmware segue os comandos do `ds4-tools`; o app não
  inventa valores de calibração numéricos e não tenta gravar zona morta na
  flash do controle.
- A interface está em português do Brasil. A documentação tem versão em
  inglês neste mesmo repositório.
- Controles identificados como clone têm os comandos de firmware bloqueados,
  como no site oficial; o processamento em software continua disponível.
- Testes automatizados de calibração/gravação usam um dispositivo falso. Os
  testes de leitura, o backup e o controle virtual foram verificados no
  aparelho físico; as gravações permanentes são ações manuais e explícitas do
  usuário.

## Status de validação

- 42 testes `pytest` aprovados (`python -m pytest -q`).
- Testes de protocolo com `hidapi` falso para identificação, NVS, leitura do
  flash mirror, comandos de centro/faixa e sequência de gravação permanente.
- Validação no DualShock 4 v2 físico (driver HID padrão): identificação,
  leitura de entrada a ~250 Hz, consulta de NVS, backup do flash mirror de
  2048 bytes (~6 s) e mapeamento de botões/analógicos.
- Validação ponta a ponta da interface via Playwright (Chrome): zona morta,
  captura/edição de centro, toggle do controle virtual, backup pela UI,
  consulta de NVS, modal de ajuda e screenshots.
- Controle virtual verificado por XInput: os eixos recebidos refletem o
  processamento e o dispositivo é removido ao desligar.

## Desenvolvimento

```powershell
# Dependências de desenvolvimento e testes
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt

# Testes automatizados (42)
.\.venv\Scripts\python.exe -m pytest -q

# Servidor em primeiro plano para desenvolvimento
.\.venv\Scripts\python.exe -m app.main --port 8765
```

O workflow [.github/workflows/tests.yml](.github/workflows/tests.yml) roda o
`pytest` em `windows-latest` com Python 3.12.

Estrutura principal:

```text
app/
  processing.py       normalização, zona morta radial, curva e validação
  config_store.py     persistência de configuração e backups JSON
  ds4.py              camada hidapi, parser HID, NVS, flash mirror, comandos
  virtual_pad.py      saída Xbox 360 via vgamepad (XInput)
  service.py          thread de leitura, comandos, estatísticas e snapshot
  server.py           aiohttp: REST, WebSocket 30 Hz e arquivos estáticos
  main.py             ponto de entrada do servidor
  static/             interface (HTML, CSS, JavaScript puro e ícones)
launch.py             inicia o servidor local e abre a janela do app
DS4 Studio.cmd        atalho de execução no Windows
tests/                42 testes (processing, ds4, config, service, servidor)
docs/
  PROTOCOLO.md        relatório de entrada, features, NVS e modelo matemático
  screenshots/        capturas usadas na documentação
upstream/ds4-tools/   cópia preservada do projeto original (no fork público)
```

## Créditos

- **[the_al](https://github.com/dualshock-tools)** e o projeto
  **[ds4-tools](https://github.com/dualshock-tools/ds4-tools)** — pesquisa de
  protocolo, comandos de calibração/NVS, leitura do flash mirror e scripts
  originais. Este repositório é um fork desse projeto (MIT).
- **[DualShock Calibration GUI](https://github.com/dualshock-tools/dualshock-tools.github.io)**
  — referência de fluxo e comportamento do firmware (MIT).
- **[trezor/cython-hidapi](https://github.com/trezor/cython-hidapi)** —
  acesso HID via `hidapi`.
- **[aio-libs/aiohttp](https://github.com/aio-libs/aiohttp)** — servidor HTTP
  e WebSocket.
- **[yannbouteiller/vgamepad](https://github.com/yannbouteiller/vgamepad)** e
  **[nefarius/ViGEmBus](https://github.com/nefarius/ViGEmBus)** — controle
  virtual Xbox 360.
- **[Microsoft Playwright](https://github.com/microsoft/playwright-python)** e
  **[pytest](https://github.com/pytest-dev/pytest)** — validação e testes.

Os créditos completos, avisos de licença de terceiros e observações de marcas
estão em [`THIRD_PARTY_NOTICES.txt`](THIRD_PARTY_NOTICES.txt).

## Licença

MIT. O projeto pai `ds4-tools` é Copyright (c) 2024 the_al; as novas
contribuições e a interface do DS4 Studio são Copyright (c) 2026 Miguel156.
Veja [`LICENSE`](LICENSE) e a licença original preservada em
[`upstream/ds4-tools/LICENSE.txt`](upstream/ds4-tools/LICENSE.txt).

DS4 Studio não é afiliado, patrocinado ou endossado pela Sony Interactive
Entertainment, pela Microsoft ou pela Nefarius Software Solutions. DualShock,
PlayStation, Xbox e Windows são marcas de seus respectivos donos. Use por sua
conta e risco; leia a seção de segurança antes de gravar na memória do controle.
