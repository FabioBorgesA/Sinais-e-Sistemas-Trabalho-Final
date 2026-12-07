# Sinais-e-Sistemas-Trabalho-Final

Projeto Final de TI0116 Sinais e Sistemas (UFC), 2026.2: receptor de um canal FDM com
projeto de filtro passa-baixas de tempo discreto. Grupo **G07** (canal 2, fc = 6300 Hz).

## Estrutura

| Caminho | Conteúdo |
|---|---|
| `dados/` | `canal_G07.csv` e `parametros_G07.txt`, fornecidos pelo professor |
| `demodulador.py` | Demodulador fornecido pelo professor (**não alterar**) |
| `receptor/configuracao.py` | Grupo e caminhos dos arquivos |
| `receptor/parametros.py` | Leitura do arquivo de parâmetros |
| `receptor/sinal.py` | Leitura do sinal e translação para a banda base |
| `receptor/espectro.py` | Densidade espectral (Welch) e potência por banda |
| `receptor/mascara.py` | Máscara compartilhada dos filtros, definida na etapa 3 |
| `receptor/especificacao.py` | Dedução da máscara a partir dos dados (etapa 3) |
| `receptor/calibracao_de_atraso.py` | Escolha do atraso do IIR pelo atraso de grupo e pelo fator Q |
| `receptor/recepcao.py` | Chamada ao demodulador, limite de atraso, BER, fator Q, abertura e diagrama de olho |
| `receptor/analise_espectral.py` | Potência de cada canal comparada à do nosso |
| `receptor/translacao.py` | Onde cai cada canal após a translação (termos de diferença e soma) |
| `receptor/resposta.py` | Resposta em frequência (módulo, fase, atraso de grupo) e verificação da máscara, para FIR e IIR |
| `receptor/fir.py` | Projeto do FIR com janela de Kaiser e comparação com as janelas clássicas |
| `receptor/estudo_de_ordem.py` | Avaliação de cada tamanho de filtro e busca do ponto de falha, para FIR e IIR |
| `receptor/projeto.py` | Dados do grupo e filtros FIR/IIR adotados (compartilhados pelas etapas) |
| `receptor/iir.py` | Projeto do IIR elíptico em SOS, aplicação causal e ordens das famílias |
| `receptor/graficos.py` | Estilo comum das figuras do relatório |
| `receptor/resultados.py` | Gravação dos números em `resultados.json` (uma seção por etapa) |
| `etapa4b_projeto_iir.py` | Projeto IIR e figuras de resposta |
| `etapa5_recepcao_iir.py` | Recepção IIR e calibração do atraso |
| `etapa6_estudo_de_ordem_iir.py` | Estudo de ordens reduzidas do IIR |
| `testes/` | Testes automatizados (pytest) |
| `figuras/` | Gráficos gerados para o relatório |
| `texto_decodificado.txt` | Texto recuperado (entregável c) |
| `bits_de_referencia.npy` | Bits corretos, obtidos com o FIR, para BER e validação cruzada |

## Como usar

```bash
pip install -r requirements.txt
python main.py        # roda todas as etapas do zero (cerca de 5 s)
python -m pytest      # roda os testes, incluindo as regras do enunciado
```

`main.py` executa, em ordem:

| Script | Etapa do enunciado | Saídas |
|---|---|---|
| `etapa1_analise_espectral.py` | 1 | `espectro_r.png` |
| `etapa2_translacao.py` | 2 | `espectro_v.png`, `espectro_v_guarda.png` |
| `etapa3_especificacao_da_mascara.py` | 3 | `mascara_sobre_espectro.png` |
| `etapa4a_projeto_fir.py` | 4a | `fir_modulo.png`, `fir_passagem.png`, `fir_fase.png`, `fir_atraso_de_grupo.png` |
| `etapa4b_projeto_iir.py` | 4b | `iir_modulo.png`, `iir_passagem.png`, `iir_fase.png`, `iir_atraso_grupo.png` |
| `etapa5_recepcao_fir.py` | 5 (FIR) | `texto_decodificado.txt`, `bits_de_referencia.npy`, `fir_varredura_de_atraso.png`, `fir_olho.png` |
| `etapa5_recepcao_iir.py` | 5 (IIR) | `iir_varredura_de_atraso.png`, texto/CRC e BER comparada aos bits do FIR |
| `etapa6_estudo_de_ordem_fir.py` | 6 (FIR) | `fir_ber_por_n.png`, `fir_fator_q_por_n.png` |
| `etapa6_estudo_de_ordem_iir.py` | 6 (IIR) | `iir_ber_ordem.png`, `iir_fator_q_por_ordem.png` |

Todos os números vão para `resultados.json`, uma seção por etapa. `main.py` executa as etapas na ordem
do enunciado. As etapas IIR 5 e 6 podem ser executadas individualmente após a recepção FIR gerar
`bits_de_referencia.npy`. `verificar_base.py` confere dados, limites e demodulador.

## Como validar

| Comando | O que confere |
|---|---|
| `python -m pytest` | Testes de cálculos, regras do enunciado e recuperação da mensagem com os dados reais |
| `python -m pytest -v` | O mesmo, com o nome de cada teste |
| `python -m pytest --cov --cov-report=term-missing` | Quanto do pacote `receptor/` os testes cobrem e quais linhas ficaram de fora |
| `ruff check .` | Estilo, nomes, armadilhas comuns e complexidade (máximo 5 caminhos por função) |
| `python verificar_base.py` | Dados, limites do arquivo e conexão com o demodulador |
| `python main.py` | Gera tudo do zero; confira o texto e os 3 CRCs OK |

## Exemplo para os ramos FIR e IIR

```python
from receptor.configuracao import caminho_do_sinal, caminho_dos_parametros
from receptor.parametros import ler_parametros
from receptor.sinal import ler_sinal, transladar_para_banda_base
from receptor.mascara import MASCARA
from receptor.recepcao import receber, abertura_do_olho

parametros = ler_parametros(caminho_dos_parametros())
v = transladar_para_banda_base(ler_sinal(caminho_do_sinal()), parametros)
# y = sosfilt(sos, v) ou lfilter(b, 1, v)
# Para o IIR: resposta_de_secoes(sos, fs) e verificar_mascara(resposta, MASCARA)
# Atraso do IIR: varra candidatos com fator_q_por_atraso(y, atrasos, np.load('bits_de_referencia.npy'))
# resultado = receber(y, atraso)
# resultado.mensagem, resultado.crc_ok, resultado.bits, resultado.amostras_de_decisao
```

Limite importante: o arquivo tem 76.800 amostras, então o atraso do filtro deve ser
no máximo 431 amostras (FIR com N ≤ 863). Use `maior_fir_suportado(len(sinal))`.
