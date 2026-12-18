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
| **Versão** | 1.1.0 |
| **Plataforma** | Windows 10 e 11 (x64) |
| **Controle** | DualShock 4 v1/v2 por USB (`054C:05C4` e `054C:09CC`) |
| **Driver** | HID padrão do Windows (`HidUsb`); sem Zadig e sem troca de driver |
| **Execução** | **Executável portátil sem Python** em [`assets/DS4-Studio-1.1.0.exe`](assets/DS4-Studio-1.1.0.exe) (21,8 MB); ou código-fonte em Python 3.11+ |
| **Interface** | Página web local (`aiohttp`) aberta em janela do Chrome ou Edge |
| **Saída de jogo** | Opcional: controle virtual Xbox 360 via ViGEmBus/vgamepad (XInput) |
| **Dependências** | HIDAPI e vgamepad inclusos no executável; instalador oficial do driver ViGEmBus 1.22.0 embutido e acionável pela interface |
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

## Novidades da versão 1.1.0

- **Rolagem corrigida:** o painel **Feedback ao vivo** não fica mais preso
  (`position: sticky`) por cima da seção de calibração ao descer a tela. Ele
  acompanha a rolagem normalmente em qualquer altura de janela.
- **Executável portátil sem Python:** [`assets/DS4-Studio-1.1.0.exe`](assets/DS4-Studio-1.1.0.exe)
  reúne Python 3.14, `aiohttp`, HIDAPI, `vgamepad`, a interface e o instalador
  oficial do ViGEmBus em um único `.exe` para Windows x64. Não é preciso
  instalar Python, pip nem dependências. O hash SHA-256 está em
  [`assets/DS4-Studio-1.1.0.sha256.txt`](assets/DS4-Studio-1.1.0.sha256.txt).
- **Painel Dependências, avisos e bloqueio:** o app verifica HIDAPI,
  `vgamepad` e o serviço do driver **ViGEmBus**. Se uma dependência faltar, a
  parte que depende dela fica bloqueada com um aviso explícito:
  - sem **HIDAPI**, ficam bloqueados o feedback ao vivo, os ajustes manuais e a
    calibração/gravação no controle;
  - sem **vgamepad** ou sem o driver **ViGEmBus** em execução, o controle
    virtual Xbox 360 fica bloqueado, com o switch desabilitado e a explicação
    na tela. O bloqueio também é aplicado no servidor.
- **Instalador de dependência embutido:** o executável carrega o instalador
  oficial **ViGEmBus 1.22.0** (assinado pela Nefarius Software Solutions). Em
  **Dependências → Instalar ViGEmBus**, o app mostra um aviso explicando que o
  driver é obrigatório para o controle virtual, pede confirmação e abre o
  instalador com permissão de administrador (UAC). O status é verificado
  automaticamente; se o driver já estiver instalado, nenhum instalador é
  aberto. HIDAPI e `vgamepad` já vão incluídos no `.exe`.
- **Aviso na primeira execução:** o executável não é assinado digitalmente, então
  o Windows SmartScreen pode mostrar "Windows protegeu o computador". Se você
  baixou o arquivo deste repositório, confira o SHA-256 e use **Mais
  informações → Executar assim mesmo**.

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
  botões. Atualização suave a cerca de 30 Hz via WebSocket. O painel rola junto
  com a página e não sobrepõe mais a seção de calibração.
- **Dependências e bloqueio seguro** — painel com o estado de HIDAPI, `vgamepad`
  e ViGEmBus, avisos de que são necessários ao funcionamento correto, bloqueio
  visual e no servidor das partes afetadas e botão **Instalar ViGEmBus** para o
  instalador oficial embutido no executável.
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
- **Qualidade** — 50 testes automatizados com `pytest` e workflow de CI no
  GitHub Actions para Windows.

## Screenshots

| Calibração no controle e memória | Guia rápido |
| :---: | :---: |
| ![Calibração de centro, faixa e memória, com backups e status NVS](docs/screenshots/03-calibracao-memoria.png) | ![Modal Como usar com cinco passos](docs/screenshots/04-como-usar.png) |

| ViGEmBus ausente: aviso e instalação | Confirmação do instalador embutido |
| :---: | :---: |
| ![Painel Dependências com o driver ViGEmBus ausente e o botão Instalar ViGEmBus](docs/screenshots/06-dependencias-vigembus-ausente.png) | ![Diálogo de confirmação explicando o UAC e o bloqueio sem o driver](docs/screenshots/07-confirmar-instalacao-vigembus.png) |
| **Feedback ao vivo bloqueado sem HIDAPI** | **Rolagem corrigida em 1.1.0** |
| ![Tela sem HIDAPI: feedback, ajustes e calibração bloqueados, controles desabilitados e aviso no painel Dependências](docs/screenshots/09-bloqueio-hidapi.png) | ![Página rolada com o painel de feedback acompanhando a rolagem sem sobrepor a calibração](docs/screenshots/05-rolagem-feedback.png) |

Mais telas estão em [`docs/screenshots/`](docs/screenshots/), incluindo a página
completa (`01-visao-geral.png`), a confirmação de abertura do instalador
(`08-aviso-instalador-aberto.png`) e o topo com o painel de dependências
(`02-topo.png`).

## Requisitos

- Windows 10 ou 11 (x64).
- Um DualShock 4 v1 ou v2 original, conectado por **cabo USB com dados**
  (cabos somente de carga não funcionam).
- **Executável portátil:** nenhum Python ou pacote Python precisa estar
  instalado. Baixe `assets/DS4-Studio-1.1.0.exe` e execute.
- **Somente para rodar pelo código-fonte:** Python 3.11 ou mais recente (testado
  em Python 3.14) e as dependências de `requirements.txt`.
- Google Chrome ou Microsoft Edge para a janela do app. Se nenhum dos dois
  estiver disponível, o launcher abre no navegador padrão.
- **Dependências verificadas pelo app:**
  - **HIDAPI** — leitura do DualShock 4 e comandos de memória/calibração.
    Incluída no `.exe`; no código-fonte, instale com `pip install -r requirements.txt`.
  - **vgamepad** — biblioteca que envia os dados ao controle virtual Xbox 360.
    Incluída no `.exe`; no código-fonte, vem de `requirements.txt`.
  - **Driver ViGEmBus** — necessário para o controle virtual Xbox 360
    (XInput). É um driver de kernel externo; o instalador oficial 1.22.0 está
    embutido no `.exe` e pode ser aberto em **Dependências → Instalar
    ViGEmBus** (requer permissão de administrador/UAC). Se o driver já estiver
    em execução, o controle virtual funciona sem pedir administrador. **Sem
    ele, o controle virtual fica bloqueado**; ler, calibrar e fazer backup do
    controle físico não depende do ViGEmBus.
- Não é necessário instalar Zadig nem trocar o driver do controle.

## Instalação

### Opção A — executável portátil (recomendado, sem Python)

1. Baixe [`assets/DS4-Studio-1.1.0.exe`](assets/DS4-Studio-1.1.0.exe) ou o
   arquivo anexado na [release v1.1.0](https://github.com/Miguel156/ds4-studio/releases/tag/v1.1.0).
   O arquivo tem 21.782.116 bytes e SHA-256
   `50cdfe753885225ea445281d46c4e1f8b095acc8309f7ef025de550732fa0dab`.
2. Confira o hash (opcional, recomendado):

   ```powershell
   Get-FileHash .\DS4-Studio-1.1.0.exe -Algorithm SHA256
   ```

   O valor deve bater com
   [`assets/DS4-Studio-1.1.0.sha256.txt`](assets/DS4-Studio-1.1.0.sha256.txt).
3. Dê dois cliques no `.exe`. Ele extrai os arquivos para a pasta temporária do
   usuário e inicia o servidor local em `http://127.0.0.1:8765/`, abrindo a
   janela do app no Chrome ou Edge. Se já houver uma instância rodando, o
   executável apenas abre outra janela.
4. Abra o painel **Dependências** no topo: HIDAPI e `vgamepad` devem aparecer
   como **Incluída**. Para usar o controle virtual, o **Driver ViGEmBus** deve
   aparecer como **Em execução**; se estiver ausente, clique em **Instalar
   ViGEmBus** e conclua o assistente com permissão de administrador.

Os dados do executável ficam em `%LOCALAPPDATA%\DS4 Studio\data\` (configuração,
backups e logs). A primeira extração pode levar alguns segundos. Não é
necessário Python, `pip`, Git ou instalar o aplicativo.

### Opção B — a partir do código-fonte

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

Se `assets\DS4-Studio-1.1.0.exe` estiver presente, o `DS4 Studio.cmd` prefere o
executável portátil e só usa o `.venv` quando o EXE não existe.

O `launch.py` inicia o servidor local em segundo plano (se ainda não estiver
rodando), espera a saúde do servidor em `http://127.0.0.1:8765/` e abre uma
janela no modo app do Chrome ou do Edge. Se já houver uma instância, ele apenas
abre uma nova janela.

Para criar um atalho: clique com o botão direito em `DS4 Studio.cmd` →
**Enviar para → Área de trabalho (criar atalho)**. Se preferir apontar direto
para o Python sem janela de console, use como destino
`.venv\Scripts\pythonw.exe` e `launch.py` como argumento, com a pasta do projeto
em **Iniciar em**.

Para gerar o executável portátil a partir do código-fonte:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
powershell -ExecutionPolicy Bypass -File packaging\build_exe.ps1
```

O script usa PyInstaller (`--onefile --windowed`), embute `app/static` e
`app/vendor/vigembus` e grava `assets/DS4-Studio-1.1.0.exe` e o `.sha256.txt`.

## Como usar

Antes de tudo, confira o painel **Dependências** no topo da página. Ele é a
fonte de verdade sobre o que está disponível: se HIDAPI ou `vgamepad` faltarem,
as áreas dependentes aparecem cobertas por um aviso de bloqueio e seus controles
ficam desabilitados; se o driver ViGEmBus faltar ou estiver parado, o switch do
**Controle virtual Xbox 360** fica desabilitado com a explicação e o botão
**Instalar ViGEmBus** é exibido.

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
- Os backups ficam em `backups/` dentro da pasta de dados como JSON com
  `sha256` e `data_hex` (2048 bytes em hexadecimal) e podem ser baixados pela
  própria interface. No executável, a pasta de dados é
  `%LOCALAPPDATA%\DS4 Studio\data`; no código-fonte, é `data/`.
- **Atenção:** como alerta o projeto original, gravações de firmware podem
  deixar o controle inutilizável em casos raros. Use por sua conta e risco e
  não desconecte o cabo durante o salvamento.
- A restauração automática do backup no controle não é suportada pelo
  firmware; o backup serve como registro e para conferência.

## Controle virtual Xbox 360

O controle virtual depende de **três peças**: HIDAPI (leitura do controle
físico), `vgamepad` (ponte Python) e o driver **ViGEmBus** em execução. No
executável, HIDAPI e `vgamepad` já vão incluídos; o instalador oficial do
ViGEmBus 1.22.0 também, e pode ser aberto pelo painel **Dependências**. Sem o
driver, o switch fica bloqueado; com ele ausente ou parado, o backend também
recusa ativar o controle virtual e informa o motivo. A instalação do driver
pede privilégios de administrador (UAC) e é uma ação explícita sua.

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
Os arquivos de tempo de execução ficam na pasta de dados:

- no executável: `%LOCALAPPDATA%\DS4 Studio\data\`;
- no código-fonte: `data/` do projeto;
- é possível sobrescrever com a variável `DS4STUDIO_DATA_DIR` ou com
  `--data-dir <pasta>`.

- `config.json`: zona morta, curva, centro e faixa em software;
- `backups/`: backups do flash mirror;
- `logs/`: logs do servidor e do launcher (`ds4studio.log`, `launcher.log`).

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
- O executável portátil é gerado com PyInstaller em arquivo único e **não é
  assinado digitalmente**; o SmartScreen pode exibir um aviso na primeira
  execução. O código-fonte é público e o SHA-256 de cada build está em
  `assets/`. Não há atualização automática nem instalador do aplicativo: o
  arquivo é portátil e pode ser executado de qualquer pasta.
- O instalador do ViGEmBus embutido é o binário oficial assinado da versão
  1.22.0; a abertura com UAC não foi automatizada nos testes de CI. Se o
  antivírus ou o UAC bloquear o instalador, baixe-o diretamente de
  [nefarius/ViGEmBus/releases](https://github.com/nefarius/ViGEmBus/releases/tag/v1.22.0).
- Testes automatizados de calibração/gravação usam um dispositivo falso. Os
  testes de leitura, o backup e o controle virtual foram verificados no
  aparelho físico; as gravações permanentes são ações manuais e explícitas do
  usuário.

## Status de validação

- **50 testes `pytest` aprovados** (`python -m pytest -q`), incluindo novos
  testes de detecção de dependências, bloqueio no serviço, instalação pelo
  instalador embutido (com launcher falso) e snapshot/API.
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
- **Correção da rolagem (1.1.0):** validada com Playwright/Chrome em janelas
  1440×1000 e 1643×1271; o painel Feedback ao vivo acompanha exatamente os
  450 px de rolagem e mantém 20 px de folga antes da calibração.
- **Cenários de dependências na UI (1.1.0):** com ViGEmBus ausente, o controle
  virtual e o switch ficam bloqueados, o botão Instalar ViGEmBus aparece e o
  fluxo de confirmação + launcher embutido foi exercitado; sem HIDAPI, Feedback,
  Ajustes e Calibração ficam cobertos por avisos e desabilitados; com tudo
  pronto, o painel mostra HIDAPI/vgamepad **Incluída** e ViGEmBus **Em execução**.
- **Executável portátil (1.1.0):** `DS4-Studio-1.1.0.exe` (21.782.116 bytes,
  SHA-256 `50cdfe75…`) foi gerado com PyInstaller 6.22.3 e validado em pasta
  isolada, com `PYTHONHOME`/`PYTHONPATH` inválidos e `PATH` sem Python. O
  processo windowed subiu como `packaged:true`, versão 1.1.0, serviu a UI,
  WebSocket, HIDAPI/vgamepad como **Incluída**, instalador ViGEmBus disponível
  e rolagem correta, sem erros de JavaScript. O instalador oficial ViGEmBus foi
  conferido por Authenticode (assinante Nefarius Software Solutions e.U.; status
  `Valid`); a execução real do UAC não foi disparada na automação.

## Desenvolvimento

```powershell
# Dependências de desenvolvimento e testes
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt

# Testes automatizados (50)
.\.venv\Scripts\python.exe -m pytest -q

# Servidor em primeiro plano para desenvolvimento
.\.venv\Scripts\python.exe -m app.main --port 8765

# Gerar o executável portátil (assets/DS4-Studio-1.1.0.exe)
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
powershell -ExecutionPolicy Bypass -File packaging\build_exe.ps1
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
  dependencies.py     sonda HIDAPI/vgamepad/ViGEmBus e instalador embutido
  paths.py            caminhos em código-fonte e no executável congelado
  browser.py          descoberta de Chrome/Edge e abertura da janela do app
  service.py          thread de leitura, comandos, estatísticas e snapshot
  server.py           aiohttp: REST, WebSocket 30 Hz e arquivos estáticos
  main.py             ponto de entrada do servidor
  static/             interface (HTML, CSS, JavaScript puro e ícones)
  vendor/vigembus/    instalador oficial ViGEmBus 1.22.0 + licença BSD-3-Clause
launch.py             inicia o servidor local e abre a janela do app
DS4 Studio.cmd        atalho de execução no Windows
ds4_studio.py         entrada do executável PyInstaller
packaging/            script de build e metadados de versão do EXE
assets/               executável portátil 1.1.0 e SHA-256 para publicação
tests/                50 testes (processing, ds4, config, service, servidor, dependências)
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
- **[PyInstaller](https://pyinstaller.org/)** — empacotamento do executável
  portátil (GPLv2 com exceção do bootloader; ver créditos de terceiros).
- **Instalador oficial ViGEmBus 1.22.0** — Copyright (c) 2016-2020 Nefarius
  Software Solutions e.U., licença BSD-3-Clause; redistribuído sem modificações
  em `app/vendor/vigembus/`, com a licença preservada ao lado do binário.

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
