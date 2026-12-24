# uso: r.sh NN < comando ; espera a saída
cd /c/Users/User/estaca/testes_geo5/saida; cat > tmp_$1; mv tmp_$1 cmd_$1.py
for i in $(seq 1 200); do [ -f cmd_$1.out ] && break; sleep 0.5; done; cat cmd_$1.out
