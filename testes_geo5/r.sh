# uso: r.sh NN < comando ; espera a saída (até 110 s)
cd /c/Users/User/estaca/testes_geo5/saida; cat > tmp_$1; mv tmp_$1 cmd_$1.py
for i in $(seq 1 220); do [ -f cmd_$1.out ] && break; sleep 0.5; done; cat cmd_$1.out 2>/dev/null || cat cmd_$1.log
