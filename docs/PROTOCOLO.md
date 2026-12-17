# Protocolo e modelo de calibração do DS4 Studio

Este documento registra o que o DS4 Studio lê e envia ao DualShock 4 e como a
camada de software transforma os valores brutos antes de mostrar ou de enviar
ao controle virtual. As fontes principais são o projeto
[ds4-tools](https://github.com/dualshock-tools/ds4-tools) (commit `94e8d94`) e o
[DualShock Calibration GUI](https://github.com/dualshock-tools/dualshock-tools.github.io),
além de testes de leitura feitos em um DualShock 4 v2 original.

## 1. Transporte

- Windows 10/11 com o driver HID padrão (`HidUsb`), sem Zadig e sem troca de
  driver. O acesso é feito com o pacote `hidapi` do PyPI.
- O DS4 expõe uma interface HID de controle com `interface_number == 3`,
  `usage_page == 1`, `usage == 5`; os IDs USB suportados são
  `054C:05C4` (v1) e `054C:09CC` (v2).
- O DS4 Studio usa apenas USB. Relatórios Bluetooth não foram testados.
- Relatórios de feature lidos pelo `hidapi` incluem o report ID no primeiro
  byte. Relatórios enviados são completados com zeros até 64 bytes.

## 2. Relatório de entrada USB

Tamanho 64 bytes, report ID `0x01`:

| Byte | Conteúdo |
| --- | --- |
| 0 | Report ID `0x01` |
| 1 | Analógico esquerdo, eixo X (`0..255`) |
| 2 | Analógico esquerdo, eixo Y (`0..255`) — bruto menor = para cima |
| 3 | Analógico direito, eixo X (`0..255`) |
| 4 | Analógico direito, eixo Y (`0..255`) — bruto menor = para cima |
| 5 | Botões 1: nibble baixo = D-pad (`0` cima, `1` cima-direita, `2` direita, `3` baixo-direita, `4` baixo, `5` baixo-esquerda, `6` esquerda, `7` cima-esquerda, `8` neutro); `0x10` quadrado, `0x20` X, `0x40` círculo, `0x80` triângulo |
| 6 | Botões 2: `0x01` L1, `0x02` R1, `0x04` L2, `0x08` R2, `0x10` Share, `0x20` Options, `0x40` L3, `0x80` R3 |
| 7 | Botões 3: `0x01` PS, `0x02` touchpad; nibble alto é um contador de sequência |
| 8 | Gatilho L2 analógico (`0..255`) |
| 9 | Gatilho R2 analógico (`0..255`) |
| 10+ | Touchpad, IMU, bateria e outros campos; não são usados pela interface |

O parser está em `app/ds4.py` (`parse_input_report`).

## 3. Identificação e autenticidade

- **GET feature `0xA3`** (49 bytes incluindo o report ID). Após remover o byte
  do report, `data[0:16]` é a data de compilação ASCII, `data[16:32]` a hora,
  `data[32:34]` e `data[34:36]` são HW major/minor em little-endian,
  `data[36:40]` e `data[40:42]` são SW major/minor. A placa é derivada de
  `hw_minor` (por exemplo, família `0x74` → JDM-040; `0xb4` → JDM-055).
- **GET feature `0x81`** é usado como teste de originalidade. Se responder,
  o controle é tratado como original; se falhar, como clone. Em clones, os
  botões de firmware são bloqueados, como no site do projeto.

## 4. Memória, NVS e backup

- **Consultar status:** enviar feature `0x08` com `[0xFF, 0x00, 0x0C]` e ler
  feature `0x11`; o byte `raw[1]` é o código: `1` = temporário, `0` =
  permanente/liberado; outros valores = desconhecido.
- **Ler o flash mirror (2048 bytes):** para cada offset `0x000, 0x002, ...,
  0x7FE`, enviar `0x08` com `[0xFF, hi, lo]`, ler `0x11` e acumular
  `raw[1:3]`. É uma operação somente leitura; no controle de teste levou
  cerca de 6 s e gerou os 2048 bytes esperados.
- **Salvar permanentemente:** a sequência do `ds4-tools` é enviar feature
  `0xA0` com `[10, 2, 0x3E, 0x71, 0x7F, 0x89]` (liberar) e depois
  `0xA0` com `[10, 1, 0]` (lock/consolidar). O DS4 Studio sempre cria um
  backup automático antes dessa sequência.
- **Reiniciar o controle:** feature `0xA0` com `[4, 1, 0]`; alterações
  temporárias não salvas são descartadas e o controle reconecta.

O backup é um registro JSON com `format`, `created_at`, `note`, `device`,
`size`, `sha256` e `data_hex` (4096 caracteres hex). Ele serve para auditoria
e recuperação de referência, mas o firmware do DS4 não oferece restauração
arbitrária do espelho pelo site/ferramenta; trate a gravação permanente como
uma operação de risco e mantenha o backup.

## 5. Comandos de calibração de fábrica

Os comandos usam feature `0x90` (SET) e respondem por features `0x91` e `0x92`
(GET). O app compara os quatro primeiros bytes das respostas, em big-endian:

| Ação | Enviar `0x90` (payload) | Esperado em `0x91` | Esperado em `0x92` |
| --- | --- | --- | --- |
| `center_begin` | `[1, 1, 1]` | `0x91010101` | `0x920101FF` |
| `center_sample` | `[3, 1, 1]` | `0x91010101` | `0x920101FF` |
| `center_store` | `[2, 1, 1]` | `0x91010102` | `0x92010101` |
| `range_begin` | `[1, 1, 2]` | `0x91010201` | `0x920102FF` |
| `range_store` | `[2, 1, 2]` | `0x91010202` | `0x92010201` |

O app aguarda 0,2 s após o SET e então lê `0x91` e `0x92`. Regras adicionais:

- `center_store` só é aceito com coleta ativa e pelo menos uma amostra;
- `range_begin` zera as estatísticas de movimento observado;
- `range_store` só é aceito após 3 s e com pelo menos 60 contagens de
  movimento em X e Y nos dois analógicos;
- o firmware não permite definir zona morta, curva ou valores numéricos de
  calibração. Esses parâmetros são processados em software.

## 6. Modelo de software

Cada analógico tem uma configuração persistida em `data/config.json`:
`deadzone` (0–50%), `curve` (0,5–4), `center_x/y` (contagens 0–255),
`min_x/y` e `max_x/y` (contagens 0–255), com a validação
`min + 2 <= centro <= max - 2`.

Normalização de um eixo:

```
X = (rawX - centerX) / (maxX - centerX)      se rawX >= centerX
X = (rawX - centerX) / (centerX - minX)      caso contrário
Y = (centerY - rawY) / (centerY - minY)      se rawY <= centerY
Y = (centerY - rawY) / (maxY - centerY)      caso contrário
```

O resultado por eixo é limitado a `[-1, 1]`. Em seguida:

1. o vetor é limitado ao círculo unitário (`magnitude <= 1`);
2. se `r <= deadzone/100`, a saída é `(0, 0)`;
3. caso contrário, `s = (r - dz) / (1 - dz)` e `s = s ** curve`;
4. a saída é `(X/r * s, Y/r * s)`.

A zona morta é radial (não é um quadrado) e a reescala preserva o curso
completo até o limite. O controle virtual Xbox 360 recebe os valores depois
desse processamento. Curva, zona morta e centro em software não alteram a
memória do controle.

## 7. Mapeamento para Xbox 360 (opcional)

O controle virtual usa `vgamepad.VX360Gamepad` e o driver ViGEmBus. O
mapeamento é: X → A, círculo → B, quadrado → X, triângulo → Y; L1/R1 →
bumpers; L3/R3 → clique dos analógicos; Share/Options/PS → Back/Start/Guide;
D-pad preservado; L2/R2 analógicos → gatilhos analógicos; analógicos
esquerdo/direito processados → eixos XInput. Touchpad e IMU não são
encaminhados. O controle físico continua visível para o Windows, portanto
alguns jogos/launchers podem enxergar os dois dispositivos; o controle
virtual deve ser desligado antes de encerrar o app.

## 8. Segurança e validação

- Leitura de identificação, status NVS, relatórios de entrada e backup do
  flash mirror foram testadas no controle real.
- Os comandos de escrita (`0x90` de calibração e `0xA0` de unlock/lock/reset)
  são cobertos por testes com dispositivo falso e só são enviados pela
  interface após ações explícitas do usuário; o salvamento permanente exige
  uma calibração armazenada e um backup automático.
- Nunca desconecte o cabo USB durante a gravação permanente. O risco de
  firmware continua existindo e é o mesmo documentado pelo projeto original.

## Fontes

- [ds4-tools](https://github.com/dualshock-tools/ds4-tools) (commit `94e8d94`)
- [DualShock Calibration GUI](https://github.com/dualshock-tools/dualshock-tools.github.io)
- Issues do site sobre limitações do firmware: #15, #100, #129, #217
- [cython-hidapi](https://github.com/trezor/cython-hidapi)
