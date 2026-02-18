#!/bin/bash

NUM_REPLICAS=3          # Aqui é definido quantas réplicas criar 
PORTA_BASE=9000         # Porta de base para criação das réplicas
PORTA_SERVIDOR=8500     # Porta do servidor

echo "=== SISTEMA COM $NUM_REPLICAS RÉPLICAS ==="
echo

# Limpar
pkill -f "python.*(replica|servidor)" 2>/dev/null
rm -rf servidor_primario replica_* 2>/dev/null
sleep 1

# Réplicas
echo "Iniciando réplicas..."
for ((i=0; i<NUM_REPLICAS; i++)); do
    python3 replica.py $((PORTA_BASE + i)) &
    sleep 1
done
sleep 2

# Portas para servidor
PORTAS=""
for ((i=0; i<NUM_REPLICAS; i++)); do
    PORTAS="$PORTAS $((PORTA_BASE + i))"
done


echo "════════════════════════════════════════════════════════════════════════════"
echo "Digite em outro terminal para testar: python3 cliente.py 1 127.0.0.1 $PORTA_SERVIDOR"
echo "════════════════════════════════════════════════════════════════════════════"

# Função de limpeza 
cleanup() {
    exec 2>/dev/null
    
    echo
    echo "Encerrando sistema"
    
    # Matar servidor e réplicas 
    pkill -f "python.*servidor.py" > /dev/null 2>&1
    pkill -f "python.*replica.py" > /dev/null 2>&1
    
    sleep 0.5
    
    echo "Sistema encerrado"
    exit 0
}

# Capturar Ctrl+C 
trap cleanup INT TERM

# Executar servidor redirecionando stderr para /dev/null
python3 servidor.py $PORTA_SERVIDOR $PORTAS 2>/dev/null

cleanup