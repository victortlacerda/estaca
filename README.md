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

## O que não faz

* Camada incompressível abaixo da ponta, seção variável, base injetada e seção definida pelo usuário.
* Método de Broms para a carga horizontal e curva de Masopust para o recalque.
* Estados limites com fatores nos parâmetros do solo: φ, c e γ entram sem redução; os fatores são aplicados nas resistências.
