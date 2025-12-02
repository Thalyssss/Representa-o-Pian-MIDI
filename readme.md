Piano Visualizer 🎹

Aluno: Thalys
Disciplina: Algoritmos e programação


📝 Sobre o Projeto

O Piano Visualizer é um software educativo desenvolvido em Python que auxilia no aprendizado de piano através de visualização MIDI. Inspirado no Synthesia, o programa permite conectar um piano digital via USB e praticar músicas com feedback visual em tempo real.

✨ Funcionalidades

Visualização em Cachoeira: Notas descem em direção às teclas sincronizadas com a música.

Modo de Espera (Wait Mode): A música pausa automaticamente até o aluno acertar a nota correta.

Detecção de Acordes: Validação estrita de acordes (todas as notas devem ser tocadas juntas).

Gamificação: Sistema de partículas e feedback visual ("Perfeito!", "Bom") ao acertar notas.

Menu de Configuração: Interface gráfica para seleção de arquivos e portas MIDI.

🛠️ Tecnologias Utilizadas

Linguagem: Python 

Motor Gráfico: Pygame

Processamento MIDI: Mido & python-rtmidi

Interface (GUI): FreeSimpleGUI

🚀 Como Rodar o Projeto

1. Instalar Dependências

Certifique-se de ter o Python instalado. No terminal, execute:

pip install -r requirements.txt


2. Executar

python piano_player.py


🎮 Como Jogar

No menu inicial, clique em "Buscar" e selecione um arquivo .mid.

Escolha o seu piano na lista de dispositivos (ou use o teclado do PC/Virtual se configurado).

Ajuste a velocidade de descida.

Clique em "TOCAR AGORA".

Projeto desenvolvido para fins acadêmicos.