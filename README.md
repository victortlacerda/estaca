# Estaca isolada · GEO5 2024 Pile

Calcula e otimiza uma estaca isolada, confere o resultado no GEO5 2024 (módulo Pile) e gera a memória de cálculo em ABNT
(PDF, Word e HTML).

## Como abrir

Dê dois cliques em `PROGRAMA_GEO5.bat`. A interface abre no navegador. Na primeira vez, instale as bibliotecas:

```
pip install -r requirements.txt
```

O cálculo manual e a memória funcionam sem o GEO5. A conferência precisa do GEO5 2024 instalado; veja [GEO5.md](GEO5.md).

## O que faz

* **Seções**: circular, tubular e quadrada, escavada ou cravada.
* **Capacidade vertical**: NAVFAC DM 7.2, Effective stress e Tomlinson, à compressão e à tração, com fatores de segurança ou estados limites.
* **Recalque**: curva carga-recalque de Poulos.
* **Carga horizontal**: viga sobre apoio elástico, com kh constante, linear, ČSN 73 1004, Vesić ou Matlock e Reese.
* **Concreto armado**: flexão composta, cortante e taxa de armadura pela NBR 6118.
* **Desenho editável**: as medidas em verde são digitadas direto no corte; a vista 3D acompanha.
* **Otimizador**: varia as medidas escolhidas e lista as estacas de menor volume que passam em tudo.
* **GEO5 confere**: preenche o Pile, lê o relatório e compara valor por valor.

## Comparação com o GEO5

Sete casos calculados no app e no GEO5 2024 em 24 e 25/12/2026 (`python testes_geo5/casos.py`). A maior diferença de cada grupo:

| Caso | Capacidade e FS | Curva de recalque (kN) | Deslocamento horizontal, V e M | Seção (NRd, MRd, VRd) |
|---|---|---|---|---|
| Escavada de 12 m, NAVFAC, kh constante | 0,1 % | 0,1 % | arredondamento | 0,3 % |
| Escavada em argila, Tomlinson, estados limites, kh de Vesić | 0,1 % | 0,1 % | 1,1 % | 0,4 % |
| Quadrada cravada, Effective stress, kh da ČSN | 0,1 % | 0,5 % | 0,9 % | 1,0 % |
| Tubular cravada, com escavação e NA, kh linear | 0,1 % | 0,7 % | 0,4 % | o GEO5 não verifica |
| Ponta engastada e cabeça sem giro, kh de Matlock e Reese | 0,1 % | 0,7 % | 0,5 % | 0,9 % |
| Tracionada, com NA | 0,2 % | 0,1 % | arredondamento | 0,6 % |
| Tubular tracionada, com escavação e NA, kh linear | 0,1 % | 0,7 % | 0,4 % | o GEO5 não verifica |

Os recalques em mm ficam dentro de 3 % ou do arredondamento do relatório (0,1 mm). Com várias cargas
de projeto a seção é comparada na mais desfavorável, a que o GEO5 mostra. Na cabeça sem giro, o GEO5 recebe o momento de engastamento calculado pelo app.
O GEO5 trata a estaca tubular
como maciça no peso próprio e no recalque. O app dimensiona com a área real da parede e só usa a regra do GEO5 na tabela de comparação.

Desde 02/01/2027 o app também difere do GEO5, de propósito, em três pontos. Na tabela de comparação ele refaz a conta com a regra do GEO5:

| Ponto | App | GEO5 |
|---|---|---|
| Ponta drenada no NAVFAC | σ′v limitada à de 20 diâmetros de profundidade | σ′v inteira |
| kh que cresce com a profundidade, com escavação | conta do terreno acabado | conta do terreno original |
| Concreto acima de 40 MPa | redutor ηc (NBR 6118:2023, 8.2.10.1) | sem o redutor |

Memórias anteriores de estacas com mais de 20 diâmetros, com escavação ou com concreto acima de 40 MPa precisam ser refeitas.

## O que não faz

* Camada incompressível abaixo da ponta, seção variável, base injetada e seção definida pelo usuário.
* Método de Broms para a carga horizontal e curva de Masopust para o recalque.
* Estados limites com fatores nos parâmetros do solo: φ, c e γ entram sem redução; os fatores são aplicados nas resistências.
