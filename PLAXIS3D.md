# Estacas · PLAXIS 3D 2024.2

Loca as estacas, define o solo, monta e calcula o modelo no PLAXIS 3D (embedded beam) e mostra os resultados na mesma tela.
É independente do programa do GEO5, que está nesta mesma pasta e não foi alterado. Só trata estacas; as sapatas ficam na pasta e no
repositório `sapata`.

## Como abrir

Dê dois cliques em `PROGRAMA_PLAXIS3D.bat` e deixe a janela preta aberta. A interface abre no navegador (porta 8770).

1. **Estacas**, **DXF / DWG** ou **Coordenadas**: posicione por clique, desenho DXF ou tabela colada do Excel. Estacas com o mesmo
   **Grupo** ficam sob um bloco.
2. **Solo**: nível d'água, camadas e modelo constitutivo de cada uma, com q_s e q_b.
3. **PLAXIS 3D**: digite a senha do servidor de scripts do 3D e clique em **Rodar no PLAXIS 3D**. Isso **fecha o projeto aberto no
   PLAXIS**; a interface pede confirmação antes.

Cada rodada fica em `resultados/plaxis3d/<caso>/`, sem apagar a anterior. A senha não é gravada; para não digitar sempre, guarde-a em
`utilitarios_plaxis3d/senha_plaxis3d.txt`, que fica fora do Git.

## Rodadas no PLAXIS 3D real

Em 25/12/2026, `exemplos/plaxis3d/tutorial_bentley_caso_c_estaca.json` rodou no PLAXIS 3D 24.02.00.1144. Nenhum comando foi recusado,
todas as fases terminaram (LogInfo 0) e os resultados foram lidos.

| Uma estaca, D 1,5 m, L 20 m, 5000 kN, uma camada Mohr-Coulomb (E 5000 kPa) | Valor |
|---|---|
| Recalque do topo | 64,3 mm |
| Força normal no topo e na ponta | 4948 kN e 191 kN |
| Atrito mobilizado, de 7000 kN informados | 4756 kN |
| Recalque à mão, Randolph e Wroth (meio elástico sem fundo) | 71 mm |

A conta à mão dá 10% a mais, o que é coerente: ela não tem fundo rígido, e o modelo acaba 20 m abaixo da ponta. **Não há valor da Bentley
para comparar com esta rodada**: o Caso C do tutorial é um radier com várias estacas, e daqui só foram usados o solo e a estaca.

Em 26/12/2026, `exemplos/plaxis3d/grupo_2x2_bloco.json` também calculou até o fim, com duas camadas e a proteção da porta ligada. O solo
é fictício, então os números só testam o programa.

| Fundação | Carga | Recalque | Força normal no topo |
|---|---|---|---|
| Bloco com 4 estacas, D 0,5 m, L 14 m | 2800 kN | 4,9 mm | 681 a 708 kN por estaca, soma 2783 kN |
| Estaca isolada, D 0,4 m, L 12 m | 500 kN | 3,5 mm | 498 kN |

No mesmo dia, esse caso foi repetido no PLAXIS real com a versão 4b0cd58, que lê os resultados logo depois do cálculo e acha a fase Carga
pelo nome do Output. A leitura veio completa, sem nenhum comando ignorado, em 80 s no total, e as curvas e forças normais foram iguais às
da primeira vez.

## Proteção do projeto aberto

Antes de conectar, o programa confere qual programa atende a porta e só segue se for o PLAXIS 3D. Se for o PLAXIS 2D, outro programa
ou se não der para saber, ele para sem enviar a senha e sem fechar nada. O PLAXIS 2D costuma usar a mesma porta 10000: nesse caso, ligue
o servidor de scripts do 3D em outra, como 10010, e informe esse número na aba PLAXIS 3D. Se o PLAXIS 3D já tiver um projeto aberto, ele
é fechado, depois da confirmação na interface.

## Leitura incompleta

Numa rodada real das sapatas, o Output do PLAXIS parou de responder durante a leitura e o programa terminou com "OK". Aqui havia o mesmo
defeito. Agora:

- se o Output cair, o programa abre de novo uma vez e relê a etapa; se cair outra vez, para na hora;
- faltando curva ou força normal, mesmo que em uma só estaca, o resultado sai como **INCOMPLETO**, com o que faltou, e a saída do
  programa é 1. Os números que aparecem são parciais e não servem para uso;
- para ler de novo sem recalcular: `python programa_plaxis3d.py --resultados --abrir --pasta <pasta do caso>`;
- resultados antigos com a curva cortada também aparecem como incompletos na tela.

Aqui a reabertura e o aviso de INCOMPLETO foram testados **só com PLAXIS simulado**: nas rodadas reais de estacas o Output não caiu, e todas
foram lidas inteiras. O mesmo mecanismo passou no PLAXIS real no app de sapatas, em 26/12/2026: com uma queda, reabriu e deu os mesmos
números; com quedas seguidas, saiu INCOMPLETO. Quando o Output não reabre, o PLAXIS devolve a porta 0, e o log diz isso.

## O que já foi feito

| Parte | Situação |
|---|---|
| Locação só de estacas: clique, arranjo retangular, DXF, tabela do Excel | testada no navegador |
| Arquivo ou planilha antiga com sapatas: entram só as estacas, com aviso | testado no navegador |
| Até seis camadas, estaca isolada, grupo com bloco (placa), carga em passos e leitura dos resultados | rodou no PLAXIS 3D real |
| Outros modelos de solo: Hardening Soil, HS small, Soft Soil, Modified Cam-Clay e Linear Elastic; drenado ou não drenado A | rodou no PLAXIS 3D real, com solo fictício |
| Uso pela tela, do exemplo ao resultado | passou no PLAXIS 3D real, em 02/01/2027, com solo fictício |
| Abrir o PLAXIS 3D pela tela, com a senha já configurada, e Rodar na mesma porta | passou no PLAXIS 3D real, em 02/01/2027 |
| Atrito lateral e ponta a partir de q_s e q_b; módulo do concreto pela NBR 6118; peso descontado do solo | contas conferidas à mão |
| Resultados até o ponto de parada, quando o solo rompe antes do fim | testado com PLAXIS simulado |

"PLAXIS simulado" confere o fluxo e os comandos enviados, não os nomes e as respostas do programa real.

## O que falta

1. **Conferir no PLAXIS real** o `PROGRAMA_PLAXIS3D.bat`, a senha digitada na tela e a recusa quando o PLAXIS 2D está na porta. A proteção já deixou passar o 3D de verdade; a recusa só foi testada com respostas simuladas.
2. **Comparar com um caso conhecido**, como prova de carga ou o próprio cálculo do GEO5 desta pasta.
3. **Conversão de DWG** (`utilitarios_plaxis3d/dwg_para_dxf.bat`): precisa do ODA File Converter e ainda não foi testada.

Ainda não faz: carga horizontal ou momento, estaca inclinada ou não circular, bloco como volume, efeito de instalação, atrito
"Layer dependent" ou multilinear, ligação com o caso do GEO5 e memória de cálculo.

## Casos com os outros modelos de solo

Todos em `exemplos/plaxis3d/`, com **solo fictício**: só testam o programa e não servem para projeto. Todos rodaram no PLAXIS real: os nove primeiros
pela linha de comando e o da interface pela tela.
Os oito primeiros têm a mesma estaca (D 0,5 m, L 15 m, 700 kN) e as mesmas camadas de cima e de baixo; só muda a do meio, de 2 a 12 m.

| Arquivo | Camada do meio |
|---|---|
| `solo_mc.json` | Mohr-Coulomb drenado, a referência |
| `solo_mc_nao_drenado.json` | Mohr-Coulomb não drenado A |
| `solo_le.json` | Linear Elastic |
| `solo_hs.json` | Hardening Soil, OCR 1 |
| `solo_hssmall_ocr2.json` | HS small, OCR 2 |
| `solo_ss_ocr1.json` e `solo_ss_ocr3.json` | Soft Soil; só o OCR muda, para ver o efeito dele |
| `solo_mcc_ocr2.json` | Modified Cam-Clay, OCR 2 |
| `solo_varias_camadas.json` | seis camadas e cinco modelos juntos, drenados e não drenados |
| `locacao_solo_ficticio_interface.json` | as mesmas seis camadas e duas estacas, para abrir e rodar pela interface |

Resultados no PLAXIS 3D 24.02.00.1144, em 26/12/2026, com 700 kN na estaca:

| Caso | Recalque (mm) | N no topo (kN) | N na ponta (kN) |
|---|---|---|---|
| `solo_mc` | 4,81 | 695 | 143 |
| `solo_mc_nao_drenado` | 4,29 | 695 | 109 |
| `solo_le` | 4,81 | 695 | 143 |
| `solo_hs` | 4,37 | 696 | 117 |
| `solo_hssmall_ocr2` | 2,56 | 698 | 21 |
| `solo_ss_ocr1` | 5,11 | 696 | 160 |
| `solo_ss_ocr3` | 3,33 | 697 | 48 |
| `solo_mcc_ocr2` | 3,88 | 696 | 83 |
| `solo_varias_camadas` | 2,95 | 698 | 45 |

- **Execução**: nenhum comando ignorado, nenhum aviso, todas as fases com LogInfo 0 e curvas até 100 % da carga.
- **Parâmetros**: modelo, drenagem, pesos, resistência, OCR e as rigidezes E, E50, Eur, G0, γ0,7, λ, κ e M foram lidos no projeto salvo,
  iguais aos pedidos. Eoed, m, pref e νur foram lidos no `solo_hs`; o φ e o νur do
  Modified Cam-Clay, no `solo_mcc_ocr2`. Também iguais.
- **OCR**: muda o K0 da camada como manda K0 = K0nc·OCR − νur/(1 − νur)·(OCR − 1). No Soft Soil com OCR 3, a conta e o PLAXIS dão 1,332;
  com OCR 2, dão 0,873 no HS small e 1,160 no Modified Cam-Clay. Isso também confirma o νur desses casos.
- **Linear Elastic e Mohr-Coulomb** dão quase o mesmo recalque, 4,810 e 4,814 mm. Os dois têm o mesmo E e ν, e a estaca está a 49 % da
  resistência informada. É coerente com pouca plastificação do solo, mas os pontos plásticos não foram olhados.

Pela tela, em 02/01/2027, `locacao_solo_ficticio_interface.json` rodou sem avisos do PLAXIS (600 kN por estaca, L 15 m):

| Estaca | Recalque (mm) | N no topo (kN) | N na ponta (kN) | Resistência mobilizada |
|---|---|---|---|---|
| E1, D 0,5 m | cerca de 2,4 (lido no gráfico) | 592 | 28 | 41 % |
| E2, D 0,6 m | 2,12 | 596 | 32 | 32 % |

Nessa rodada não foram testados o `PROGRAMA_PLAXIS3D.bat` nem a digitação da senha.

O que conferir numa nova rodada:

- `modelo_info.json`: nenhum `[ignorado]` em `log_api`, `avisos` vazio (o PLAXIS ficou com os valores pedidos) e fases sem erro;
- no Input: modelo, drenagem, parâmetros e OCR de cada camada;
- nos resultados: leitura completa, curva até 100 % e força normal no topo perto da carga.

## Sem a interface

| Arraste sobre | Faz |
|---|---|
| `utilitarios_plaxis3d/CONFERIR_CASO_PLAXIS3D.bat` | um `.json`: mostra o resumo e os avisos, sem abrir o PLAXIS |
| `utilitarios_plaxis3d/RODAR_CASO_PLAXIS3D.bat` | um `.json`: monta, calcula e lê os resultados |
| `utilitarios_plaxis3d/RESULTADOS_PLAXIS3D.bat` | a pasta do caso, ou nada para o mais recente: lê o Output |

O `.json` pode ser um caso de `exemplos/plaxis3d/` ou o arquivo baixado da interface. No terminal:

```
python programa_plaxis3d.py --caso x.json [--so-conferir | --so-montar]
python programa_plaxis3d.py --perguntar
python programa_plaxis3d.py --resultados [--pasta resultados\plaxis3d\<caso>]
```

## Como o modelo é montado

Unidades m, kN e dia; z = 0 no terreno, negativo para baixo.

* **Solo**: um borehole, uma camada por linha; a última vai até o fundo do modelo. NA único.
* **Estaca**: `embeddedbeam` do topo para a ponta, seção circular maciça, ligação no topo padrão do PLAXIS (rígida).
* **Peso**: γ do concreto menos o γ médio do solo ao longo da estaca, porque o embedded beam se sobrepõe ao solo.
* **Atrito**: T = q_s·π·D por camada, ajustado a uma reta que preserva o atrito total. **Ponta**: F_max = q_b·π·D²/4.
* **Módulo**: informado ou Ecs da NBR 6118:2014, item 8.2.8.
* **Bloco**: uma placa elástica por grupo, no topo das estacas, com a carga distribuída ou pontual.
* **Domínio**: folga de máx(10·D, 0,5·L, 5 m) para os lados e máx(5 m, 0,5·L) abaixo da ponta, ou o que a interface sugerir.
* **Fases**: inicial (K0), instalação das estacas e carga em passos.

q_s e q_b são entrada do engenheiro (Aoki-Velloso, Décourt-Quaresma); o programa não os estima.

## Código e testes

`estaca/plaxis3d/` (modelo, leitura do Output, servidor local), `interface_plaxis3d/index.html`, `testes_plaxis3d/`.
`testes_plaxis3d/TESTES_SEM_PLAXIS.bat` roda tudo com um PLAXIS falso. Os exemplos ficam em `exemplos/plaxis3d/` porque o programa do GEO5
lista todo `.json` solto em `exemplos/`.

Veio de `plaxis3d-automacao`, pasta `estacas/`, ramo `feat/estacas`. Os comandos da estaca seguem o registro oficial do *PLAXIS 3D
Tutorial 01, Case C* (Bentley/Seequent, 2025.1); os do solo, malha, fases e curva vêm de `sapata/` e `soiltest/` daquele repositório, já
validados no PLAXIS 3D 2024.2.
