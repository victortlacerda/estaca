# GEO5 Pile 2024: telas mapeadas (24 e 25/12/2026)

O preenchimento está em `estaca/geo5/pile.py` e a comparação em `estaca/conferir.py`. O perfil de solo entra pelo Sheeting Check
(importa XML, Copy data) e o Pile cola num projeto novo; o resto é digitado, com leitura de volta de cada campo.

- Menu Input: Settings 2, Modulus Kh 4, Soils 5, Load 7, Geometry 8, Material 9, GWT + subsoil 10. Menu Analysis: Vertical cap. 1,
  Settlement 2 e Horizontal cap. 3 (o Settlement só aparece depois que solos, carga e geometria estão completos).
- Esperar o título do quadro (`TSubForm*.window_text()`) e a janela de diálogo; o "Edit" do Settings leva até uns 15 s. O Settings não é `TSubForm`.
- Settings > Edit (`TGeoDlgCalculationParams`), listas de cima para baixo: metodologia (0 ASD, 1 LSD); drenado (0 CSN 73 1002,
  1 Effective stress, 2 NAVFAC, 3 CTE); não drenado (0 Tomlinson, 1 NAVFAC); recalque (0 Masopust, 1 Poulos); horizontal
  (0 elástico p-y, 1 Broms). Campos: SFcp e SFtp (Brasil: 2,00 e 3,00). Com LSD, na ordem: γmφ 1,25, γmc 1,40, γmγ 1,00, γs, γb, γt, γst;
  o app manda 1,00 nos fatores dos parâmetros do solo e em γt, e os seus em γs, γb e γst.
- Settings, à direita: lista 1 = Analysis type (0 drained, 1 undrained). É global: com undrained os solos pedem cu e α de Tomlinson.
- Solo: duplo clique na linha i da grade em y = 10 + 19·i. NAVFAC: Type of soil 0 cohesive (cu, α), 1 cohesionless (φef, δ e K; listas
  0 input, 1 calculate). O nome fica fora da coluna dos números; ordem: γ, ν, [método], Eoed, γsat, [kh]. Fechar só com OK ou Cancel.
- Modulus Kh, lista: 0 input by distribution, 1 linear (k, β), 2 constant (β), 3 CSN 73 1004 (coesivo sem campo; granular com nh),
  4 Vesic (E), 5 Matlock and Reese (nh).
- Load > Add (`TSEDZ_Dlg_1_Zatizeni`): nome, N, Mx, My, Hx, Hy, botões design/service, Add e depois Cancel. Service: divide por 1,40.
- Geometry, lista 0: 0 circular, 1 circular variable, 2 pipe (d, l, t em mm, c), 3 pipe com base injetada, 4 square (a, l), 5 e 6
  definidas pelo usuário. Não há retangular. Depois h, hz e ηg (eficiência do grupo).
- Material: Catalog e User def.; o Ecm do catálogo é o módulo inicial da tabela 8.1 da NBR 6118 em GPa inteiros (C20 25000, C25 28000).
- GWT + subsoil: caixas Ground water e Incompressible subsoil (o app não usa a segunda).
- Vertical cap.: kdc, Nq (0 calculate) e Nc. Settlement: slim e botão "Edit Es" (uma janela por camada, "OK +" passa à seguinte; padrão 15 MPa).
- Horizontal cap.: No. of bars, Cover, Profile, estribo (Profile, Spacing) e, na última lista, a taxa de armadura (0 column, 1 beam).
  Seção quadrada: Cover, d1 (Bar - edge, cantos), d2 (Bar - side) e n2 (barras de lado em cada face); preencher n2 antes do cobrimento.
  Estaca tubular: o GEO5 não verifica a armadura e os campos não existem.
- Lista 0 do Horizontal cap.: 0 "Find max. values automatically", 1 "Displacement load", 2 em diante as cargas. A cabeça sem giro (Rotation)
  só é liberada em "Displacement load", sem força. Com força, o app manda no quadro Load o momento de engastamento que calculou e confere o resto.
- Caixas de marcar (`TEnvCheckBox`): o estado não é legível e o clique por mensagem se perde às vezes; o app clica e confere pela imagem.
- Limites: diâmetro ou lado de 0,15 a 6,00 m; slim = 0,1 mm trava o GEO5.
- Verificação vertical: usa todas as cargas, de projeto e de serviço. Na tração desconta sempre o peso próprio, Vd = |N| − Wp; na compressão
  só o soma com "Consider the self weight of pile" (quadro Load).
- kh: a profundidade z do kh crescente conta a partir do terreno original, mesmo com escavação hz (medido no modelo CSN). O app só segue essa regra na comparação; no projeto, z conta do terreno acabado. A solução do GEO5 é a
  da malha fina: com 30 trechos iguais o deslocamento sai até 1 a 7 % diferente quando o limite de camada cai no meio de um trecho.
- Ponta do NAVFAC: o GEO5 usa a tensão inteira; no projeto o app a limita à de 20 diâmetros.
- Concreto (NBR 6118, deduzido dos relatórios; sem o redutor ηc, que o app aplica no projeto): bloco retangular com 0,85·0,9·fcd na seção circular, sem descontar as barras; cortante
  com bw = 0,88·D e d = 0,80·D. Seção quadrada: flexão composta na diagonal (45°) com 0,85·fcd, sem descontar as barras (`testes_geo5/k8.py`).
- Poulos: Es médio pela espessura; Cb pela razão entre Edef da ponta e Edef médio do fuste; I = I0·Rk·Rh·Rv; depois de Rsy, reta até
  su = sy + I·Rb/(β·d·Es) + (Ru − Rsy)·l/(A·Ep), com Ru = ηg·(Rs + Rb); se Rsy passa de Ru, a curva para em Ru. Seção quadrada: d é o do
  círculo de mesma área. Tubular: entra como cheia (Ra = 1, A do círculo externo), e o peso próprio
  também é o do círculo cheio. O app só segue essa regra na comparação (`calcular(c, como_geo5=True)`); o dimensionamento usa a parede. As tabelas do app foram ajustadas a 69 leituras feitas no
  GEO5 (`testes_geo5/medidas`, `testes_geo5/ajustar_abacos.py`), porque ele se afasta das figuras do livro em até 15 % nas estacas longas.
- Relatório de referência: `testes_geo5/relatorio_referencia.txt` (d = 1,00, l = 12,00; o solo 1 entrou como cohesionless com φ = 50 e δ = 0,6
  por engano do roteiro; serve para calibrar, não como caso real). Nq calculado = 9,50 para φ = 29,5 (igual à interpolação do app).
  Poulos: Ck 0,96, Cv 0,81, Cb 1,72, β0 0,09, β 0,13, I0 0,13, Rk 1,02, Rh 1,00, Rv 0,92; Ryu 268,01 kN; sy 2,2 mm; Rc 611,93 kN.
