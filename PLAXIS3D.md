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

## Primeira rodada no PLAXIS 3D real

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

## Proteção do projeto aberto

Antes de conectar, o programa confere qual programa atende a porta e só segue se for o PLAXIS 3D. Se for o PLAXIS 2D, outro programa
ou se não der para saber, ele para sem enviar a senha e sem fechar nada. O PLAXIS 2D costuma usar a mesma porta 10000: nesse caso, ligue
o servidor de scripts do 3D em outra, como 10010, e informe esse número na aba PLAXIS 3D. Se o PLAXIS 3D já tiver um projeto aberto, ele
é fechado, depois da confirmação na interface.

## O que já foi feito

| Parte | Situação |
|---|---|
| Locação só de estacas: clique, arranjo retangular, DXF, tabela do Excel | testada no navegador |
| Arquivo ou planilha antiga com sapatas: entram só as estacas, com aviso | testado no navegador |
| Uma camada Mohr-Coulomb, estaca isolada, carga pontual e leitura dos resultados | rodou no PLAXIS 3D real |
| Solo em camadas: Mohr-Coulomb, Hardening Soil, HS small, Soft Soil, Modified Cam-Clay e Linear Elastic; drenado ou não drenado A | testado com PLAXIS simulado |
| Grupo com bloco (placa), carga em passos | testado com PLAXIS simulado |
| Atrito lateral e ponta a partir de q_s e q_b; módulo do concreto pela NBR 6118; peso descontado do solo | contas conferidas à mão |
| Curva carga × recalque, força normal ao longo da estaca, resumo por estaca, também quando o solo rompe antes do fim | testado com PLAXIS simulado |

"PLAXIS simulado" confere o fluxo e os comandos enviados, não os nomes e as respostas do programa real.

## O que falta

1. **Rodar `exemplos/plaxis3d/grupo_2x2_bloco.json` no PLAXIS 3D real**: várias camadas, bloco e quatro estacas.
2. **Conferir no PLAXIS real** os outros modelos de solo, o OCR das camadas, o botão Abrir o PLAXIS 3D e a proteção da porta. Ela só foi testada
   com respostas simuladas; se a consulta ao Windows falhar, o programa se recusa a conectar.
3. **Comparar com um caso conhecido**, como prova de carga ou o próprio cálculo do GEO5 desta pasta.
4. **Conversão de DWG** (`utilitarios_plaxis3d/dwg_para_dxf.bat`): precisa do ODA File Converter e ainda não foi testada.
5. Juntar o ramo `feat/plaxis3d` na `main`, quando o Victor autorizar.

Ainda não faz: carga horizontal ou momento, estaca inclinada ou não circular, bloco como volume, efeito de instalação, atrito
"Layer dependent" ou multilinear, ligação com o caso do GEO5 e memória de cálculo.

## Sem a interface

| Arraste sobre | Faz |
|---|---|
| `utilitarios_plaxis3d/CONFERIR_CASO_PLAXIS3D.bat` | um `.json`: mostra o resumo e os avisos, sem abrir o PLAXIS |
| `utilitarios_plaxis3d/RODAR_CASO_PLAXIS3D.bat` | um `.json`: monta e calcula |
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
