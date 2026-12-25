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
  Lista 0: 0 "Find max. values automatically", 1 "Displacement load", 2 em diante as cargas. A condição da cabeça (Rotation) só é
  liberada com uma carga escolhida.
- Concreto (NBR 6118, deduzido dos relatórios): bloco retangular com 0,85·0,9·fcd na seção circular, sem descontar as barras; cortante
  com bw = 0,88·D e d = 0,80·D.
- Poulos: Es médio pela espessura; Cb pela razão entre Edef da ponta e Edef médio do fuste; I = I0·Rk·Rh·Rv; depois de Rsy, reta até
  su = sy + I·Rb/(β·d·Es) + (Ru − Rsy)·l/(A·Ep). O GEO5 lê os ábacos com pequenas diferenças em relação às figuras da própria ajuda.
- Relatório de referência: `testes_geo5/relatorio_referencia.txt` (d = 1,00, l = 12,00; o solo 1 entrou como cohesionless com φ = 50 e δ = 0,6
  por engano do roteiro; serve para calibrar, não como caso real). Nq calculado = 9,50 para φ = 29,5 (igual à interpolação do app).
  Poulos: Ck 0,96, Cv 0,81, Cb 1,72, β0 0,09, β 0,13, I0 0,13, Rk 1,02, Rh 1,00, Rv 0,92; Ryu 268,01 kN; sy 2,2 mm; Rc 611,93 kN.
