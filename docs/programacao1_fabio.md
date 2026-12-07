# Programação 1: análise espectral, translação e ramo FIR

**Projeto Final TI0116 Sinais e Sistemas (UFC, 2026.2)**, grupo **G07**, responsável: Fábio.

Este documento registra tudo o que foi feito na parte de Programação 1: os métodos, os arquivos usados e
gerados, os números obtidos e as figuras. Ele serve de base para as seções do relatório final que tratam
das etapas 1, 2, 3, 4a, 5 e 6 do enunciado e para a comparação da etapa 7. Os números aqui vêm de
`resultados.json`; se algo for executado de novo, aquele arquivo é a fonte oficial.

---

## Sumário

1. [Resumo dos resultados](#1-resumo-dos-resultados)
2. [Como reproduzir](#2-como-reproduzir)
3. [Arquivos usados e gerados](#3-arquivos-usados-e-gerados)
4. [Etapa 1: análise espectral de r[n]](#4-etapa-1-análise-espectral-de-rn)
5. [Etapa 2: translação para a banda base](#5-etapa-2-translação-para-a-banda-base)
6. [Etapa 3: especificação da máscara](#6-etapa-3-especificação-da-máscara)
7. [Etapa 4a: projeto do FIR](#7-etapa-4a-projeto-do-fir)
8. [Etapa 5: recepção com o FIR](#8-etapa-5-recepção-com-o-fir)
9. [Etapa 6: estudo de ordem do FIR](#9-etapa-6-estudo-de-ordem-do-fir)
10. [Subsídios para a etapa 7](#10-subsídios-para-a-etapa-7)
11. [Validação](#11-validação)
12. [Decisões de projeto](#12-decisões-de-projeto)
13. [Pendências e dependências](#13-pendências-e-dependências)
14. [Referências](#14-referências)
15. [Legendas sugeridas para as figuras](#15-legendas-sugeridas-para-as-figuras)

---

## 1. Resumo dos resultados

| Item | Resultado |
|---|---|
| Texto recuperado | `TI0116 PROJETO FINAL \| GRUPO G07 \| CODIGO BP3G-NBY9` |
| CRC dos três blocos | OK, OK, OK |
| Código de verificação | **BP3G-NBY9** |
| Vizinho mais forte (4800 Hz) | +20,5 dB acima do nosso canal |
| Interferência somada em 1500 Hz após a translação | +20,2 dB acima do nosso canal |
| Distância entre as bordas (nosso canal × vizinho) | 150 Hz (675 a 825 Hz) |
| Máscara | passagem até 675 Hz (0,5 dB), rejeição a partir de 825 Hz (45 dB) |
| Limite imposto pelo arquivo | atraso ≤ 431 amostras, ou seja, FIR com N ≤ 863 |
| FIR adotado | Kaiser, N = 829, β = 3,975, corte em 750 Hz |
| Atraso do FIR | 414 amostras = 8,625 ms (constante) |
| Desempenho na máscara | ondulação de 0,09 dB (limite 0,5); atenuação de 45,1 dB (mínimo 45) |
| Menor FIR que ainda funciona | N = 129 (falha em N = 127) |
| Margem do adotado | 6,4 vezes mais coeficientes que o mínimo |

---

## 2. Como reproduzir

```bash
pip install -r requirements.txt
python main.py        # executa todas as etapas (FIR e IIR) em cerca de 5 s
python -m pytest      # 57 testes
```

Cada etapa também roda sozinha, por exemplo `python etapa4a_projeto_fir.py`. A etapa 6 precisa do
arquivo `bits_de_referencia.npy`, gerado pela etapa 5; o `main.py` já respeita essa ordem.

---

## 3. Arquivos usados e gerados

### 3.1 Entradas (fornecidas pelo professor)

| Arquivo | Conteúdo |
|---|---|
| `dados/canal_G07.csv` | Sinal recebido r[n], 76.800 amostras (1,6 s a 48 kHz) |
| `dados/parametros_G07.txt` | Portadoras, canal do grupo e fase da portadora |
| `demodulador.py` | Demodulador BPSK (não alterado; um teste confere isso) |

Parâmetros do grupo G07:

| Parâmetro | Valor |
|---|---|
| Taxa de amostragem fs | 48.000 Hz |
| Taxa de símbolos Rs | 1000 símbolos/s (BPSK) |
| Pulso | cosseno levantado, β = 0,35 |
| Portadoras | 4800, 6300, 7800, 9300 e 10.800 Hz |
| Nosso canal | canal 2, fc = 6300 Hz |
| Fase da portadora | ϕ = −2,632 rad |
| Meia banda de cada canal | (1 + β)·Rs/2 = 675 Hz |

### 3.2 Código

| Arquivo | Responsabilidade |
|---|---|
| `receptor/configuracao.py` | Grupo e caminhos dos arquivos |
| `receptor/parametros.py` | Leitura do arquivo de parâmetros; espaçamento e vizinhos imediatos |
| `receptor/sinal.py` | Leitura do sinal, conversão Hz → rad/amostra e translação v[n] |
| `receptor/espectro.py` | Densidade espectral (Welch) e potência por banda |
| `receptor/analise_espectral.py` | Potência de cada canal comparada à do nosso |
| `receptor/translacao.py` | Previsão teórica de onde cai cada canal após a translação |
| `receptor/mascara.py` | Máscara do filtro usada pelos dois ramos |
| `receptor/especificacao.py` | Dedução da máscara a partir dos dados (etapa 3) |
| `receptor/resposta.py` | Resposta em frequência, fase, atraso de grupo e verificação da máscara (FIR e IIR) |
| `receptor/fir.py` | Projeto do FIR de Kaiser e comparação com as janelas clássicas |
| `receptor/recepcao.py` | Ponte com o demodulador, limite de atraso, BER, fator Q, abertura e trechos do olho |
| `receptor/estudo_de_ordem.py` | Avaliação de cada tamanho de filtro e busca do ponto de falha (FIR e IIR) |
| `receptor/projeto.py` | Dados do grupo carregados e FIR adotado, compartilhados pelas etapas |
| `receptor/resultados.py` | Gravação dos números em `resultados.json`, uma seção por etapa |
| `receptor/graficos.py` | Estilo comum das figuras (fonte serifada, 16 cm de largura, vírgula decimal) |
| `etapa1_analise_espectral.py` … `etapa6_estudo_de_ordem_fir.py` | Um script por etapa do enunciado (inclui `etapa3_especificacao_da_mascara.py`) |
| `main.py` | Executa todas as etapas em ordem |
| `verificar_base.py` | Conferência rápida dos dados, limites e demodulador |
| `testes/` | Testes automatizados (57 no total, com os do ramo IIR) |

### 3.3 Saídas

| Arquivo | Gerado por | Conteúdo |
|---|---|---|
| `figuras/espectro_r.png` | etapa 1 | Espectro de r[n] com os cinco canais |
| `figuras/espectro_v.png` | etapa 2 | Espectro completo de v[n] |
| `figuras/espectro_v_guarda.png` | etapa 2 | Nosso canal, vizinho mais próximo e banda de guarda |
| `figuras/mascara_sobre_espectro.png` | etapa 3 | Máscara sobre o espectro de v[n], antes e depois de um filtro no limite |
| `figuras/fir_modulo.png` | etapa 4a | Módulo do FIR sobre a máscara |
| `figuras/fir_passagem.png` | etapa 4a | Faixa de passagem ampliada |
| `figuras/fir_fase.png` | etapa 4a | Fase do FIR |
| `figuras/fir_atraso_de_grupo.png` | etapa 4a | Atraso de grupo do FIR |
| `figuras/fir_varredura_de_atraso.png` | etapa 5 | Fator Q em função do atraso informado |
| `figuras/fir_olho.png` | etapa 5 | Diagrama de olho após o FIR |
| `figuras/fir_ber_por_n.png` | etapa 6 | Taxa de erro de bit em função de N |
| `figuras/fir_fator_q_por_n.png` | etapa 6 | Fator Q em função de N |
| `texto_decodificado.txt` | etapa 5 | Texto recuperado em uma linha (entregável c) |
| `bits_de_referencia.npy` | etapa 5 | 1584 bits corretos, para a BER e para validar o IIR |
| `resultados.json` | todas | Todos os números, uma seção por etapa |

---

## 4. Etapa 1: análise espectral de r[n]

### Método

- **Estimativa:** a densidade espectral de potência foi estimada pelo método de Welch (`scipy.signal.welch`),
  com segmentos de 8192 amostras e janela de Hann. A resolução resultante é de 5,86 Hz, bem menor que a
  banda de guarda de 150 Hz.
- **Potência de cada canal:** a densidade foi integrada numa faixa de ±675 Hz em torno de cada portadora,
  multiplicando a soma das amostras pela resolução em frequência.
- **Vizinhos imediatos:** o código os identifica sozinho, como as portadoras que ficam a um espaçamento
  (1500 Hz) da nossa.

### Resultado

| Portadora | Potência | Diferença para o nosso canal | Papel |
|---|---|---|---|
| 4800 Hz | −15,9 dB | **+20,5 dB** | vizinho imediato (o mais forte) |
| 6300 Hz | −36,4 dB | 0 | nosso canal |
| 7800 Hz | −17,9 dB | +18,6 dB | vizinho imediato |
| 9300 Hz | −22,0 dB | +14,4 dB | demais canais |
| 10.800 Hz | −23,2 dB | +13,3 dB | demais canais |

As diferenças confirmam o enunciado: cerca de 20 dB para os vizinhos imediatos e cerca de 14 dB para os
demais.

![Espectro de r[n]](../figuras/espectro_r.png)

### Observações para o texto

- **Pico estreito no centro do nosso canal (6,3 kHz).** Texto em ASCII tem mais bits 0 que 1, então a
  média dos símbolos BPSK não é zero e sobra uma componente discreta na portadora.
- **Potências absolutas × relativas.** Os valores absolutos dependem da normalização do arquivo, que tem
  pico de 0,9. O que importa para o projeto são as diferenças relativas.

---

## 5. Etapa 2: translação para a banda base

### Método

O sinal foi transladado com $v[n] = 2\,r[n]\cos(\Omega_c n + \phi)$, com $\Omega_c = 2\pi f_c/f_s$.
Pela propriedade da modulação, cada canal em $f_k$ gera dois termos:

$$
2\cos(\Omega_k n + \phi_k)\cos(\Omega_c n + \phi) = \cos\big((\Omega_k - \Omega_c)n + \phi_k - \phi\big) + \cos\big((\Omega_k + \Omega_c)n + \phi_k + \phi\big)
$$

- **Termo de diferença,** centrado em $|f_k - f_c|$.
- **Termo de soma,** centrado em $f_k + f_c$.

Para o nosso canal ($f_k = f_c$ e mesma fase), o termo de diferença vira a cópia em banda base e o de soma
fica em $2f_c$. O módulo `receptor/translacao.py` prevê esses centros só a partir dos parâmetros; o script
mede a potência em cada um e confere com a previsão.

### Resultado

| Centro | Termo | Origem | Relativa ao nosso canal |
|---|---|---|---|
| 0 Hz | diferença | **nosso canal (6300 Hz)** | 0 |
| 1500 Hz | diferença | **4800 e 7800 Hz, sobrepostos** | **+20,2 dB** |
| 3000 Hz | diferença | 9300 Hz | +11,9 dB |
| 4500 Hz | diferença | 10.800 Hz | +10,8 dB |
| 11.100 Hz | soma | 4800 Hz | +18,1 dB |
| 12.600 Hz | soma | nosso canal (2fc) | −2,4 dB |
| 14.100 Hz | soma | 7800 Hz | +16,1 dB |
| 15.600 Hz | soma | 9300 Hz | +11,9 dB |
| 17.100 Hz | soma | 10.800 Hz | +10,8 dB |

**Distância entre as bordas:** o nosso canal termina em 675 Hz e o vizinho mais próximo começa em
1500 − 675 = 825 Hz, o que dá 150 Hz. O código calcula isso como espaçamento − 2 × meia banda.

![Espectro completo de v[n]](../figuras/espectro_v.png)

![Nosso canal e o vizinho mais próximo](../figuras/espectro_v_guarda.png)

### Observações para o texto

- **Os dois vizinhos caem no mesmo lugar.** Como 4800 e 7800 Hz estão simétricos em torno de 6300 Hz, os
  dois vão para 1500 Hz e as potências se somam. A interferência que o filtro precisa rejeitar fica
  +20,2 dB acima do nosso canal. Esse é o número mais adequado para justificar a atenuação, mais do que
  os +20,5 dB de um vizinho isolado.
- **Ganho coerente do nosso canal.** O nosso canal é demodulado em fase, então a cópia em banda base soma
  de forma coerente e fica cerca de 2,4 dB acima do que era em r[n] (a teoria prevê 3 dB). Os vizinhos se
  dividem igualmente entre os termos de diferença e de soma. Por isso a vantagem de cada vizinho
  isolado cai, por exemplo de +20,5 para +18,1 dB no de 4800 Hz.
- **Os termos de soma ficam todos acima de 10 kHz.** O passa-baixas os elimina com muita folga; a borda
  crítica é a de 825 Hz.

---

## 6. Etapa 3: especificação da máscara

### Método

A máscara é deduzida dos dados pelo script `etapa3_especificacao_da_mascara.py` (cálculos em
`receptor/especificacao.py`). Os valores ficam gravados em `receptor/mascara.py`, para que FIR e IIR usem
exatamente a mesma máscara, e um teste garante que esse arquivo continua igual à dedução. Se os dados
mudarem, o script interrompe a execução e avisa que a máscara precisa ser atualizada.

| Parâmetro | Valor | Como foi obtido |
|---|---|---|
| Fim da passagem fp | 675 Hz | borda do nosso canal: (1 + β)·Rs/2 = 1,35 × 1000/2 |
| Início da rejeição fr | 825 Hz | borda do vizinho transladado: 1500 − 675 |
| Largura da transição | 150 Hz | fr − fp |
| Ondulação máxima na passagem | 0,5 dB pico a pico | variação de amplitude de 5,9 % (cerca de ±3 %), distorção pequena do pulso |
| Atenuação mínima na rejeição | **45 dB** | ver a dedução abaixo |

### Dedução da atenuação

| Grandeza | Valor | Origem |
|---|---|---|
| Interferência dos vizinhos acima do nosso canal | 20,2 dB | medida em v[n]: os vizinhos de 4800 e 7800 Hz somados em 1500 Hz (etapa 2) |
| Relação exigida pelo BPSK para BER = 10⁻⁶ | 10,5 dB | BER = Q(√(2x)), logo x = [erfc⁻¹(2·BER)]² |
| **Mínimo necessário** | **30,7 dB** | 20,2 + 10,5 |
| Máximo viável no arquivo | 46,7 dB | fórmula de Kaiser invertida com N = 863 e transição de 150 Hz |
| **Escolhida** | **45 dB** | maior múltiplo de 5 dB que cabe no máximo viável |
| Folga sobre o mínimo | 14,3 dB | 45 − 30,7 |
| Relação sinal-interferência após o filtro | 24,8 dB | 45 − 20,2 |

A conta trata a interferência que sobra após o filtro como se fosse ruído. É uma aproximação de projeto,
suficiente para dimensionar a ordem de grandeza da atenuação.

A fórmula de Kaiser invertida é $A = 2{,}285 \cdot \Delta\Omega \cdot (N-1) + 8$, com
$\Delta\Omega = 2\pi \cdot 150/48.000$ rad/amostra.

### Limite imposto pelo tamanho do arquivo

O demodulador amostra em $n_0 = 384 + \text{atraso}$ e depois a cada 48 amostras, num total de 1584
símbolos. A última amostra lida fica em

$$
384 + \text{atraso} + 48 \times 1583 = 76.368 + \text{atraso}.
$$

Como o arquivo tem 76.800 amostras (índices 0 a 76.799), o atraso pode ser no máximo **431 amostras**.
Para um FIR de fase linear, o atraso é $(N-1)/2$, então **N ≤ 863**. O código calcula esse limite a partir
das constantes do próprio demodulador (`maior_fir_suportado`), sem número fixo.

É esse limite que fixa o teto de 46,7 dB: com 60 dB, por exemplo, o FIR de Kaiser precisaria de cerca de
1160 coeficientes e não caberia no arquivo.

### Resultado

![Máscara do filtro sobre o espectro de v[n]](../figuras/mascara_sobre_espectro.png)

**Leitura da figura:** o nosso canal fica inteiro na faixa de passagem e os vizinhos transladados ficam
inteiros na rejeição. A curva tracejada mostra o espectro após um filtro que atende à máscara no limite:
os vizinhos caem cerca de 45 dB e terminam bem abaixo do nosso canal. A transição (675 a 825 Hz) não
tem ganho especificado, e ali quase não há energia de nenhum canal.

---

## 7. Etapa 4a: projeto do FIR

### Escolha da janela

A largura da transição é de 150 Hz, ou seja, $\Delta\Omega = 2\pi \cdot 150/48.000 = \pi/160$ rad/amostra.
Pelas regras de Oppenheim e Schafer (Tabela 7.2), o número de coeficientes necessário em cada janela
clássica é:

| Janela | Atenuação típica | N necessário | Situação |
|---|---|---|---|
| Retangular | 21 dB | 289 | atenuação insuficiente |
| Hann | 44 dB | 993 | atenuação insuficiente |
| Hamming | 53 dB | 1057 | N maior que o arquivo permite |
| Blackman | 74 dB | 1761 | N maior que o arquivo permite |
| **Kaiser** | **escolhida pelo β** | **829** | **atende** |

A janela de Kaiser foi escolhida porque é a única que deixa ajustar a atenuação exata pelo parâmetro β.
Com isso, ela entrega os 45 dB pedidos com o menor N possível, dentro do limite de 863.

### Projeto

- **Parâmetros de Kaiser:** β vem de `scipy.signal.kaiser_beta(45)`, o que dá β = 3,975. A estimativa
  inicial de N vem de `kaiserord` e é igual a 827 coeficientes.
- **Corte:** fica no meio da transição, (675 + 825)/2 = 750 Hz, porque a janela espalha o erro igualmente
  para os dois lados.
- **Coeficientes:** são gerados com `scipy.signal.firwin(N, 750, window=("kaiser", β), fs=48000)`.
- **Busca do N:** a partir da estimativa, o código aumenta N de 2 em 2 (apenas ímpares, para o atraso ser
  inteiro) até a máscara ser atendida. O resultado é **N = 829**.

| Grandeza | Valor |
|---|---|
| Número de coeficientes | 829 |
| β de Kaiser | 3,975 |
| Frequência de corte | 750 Hz |
| Atraso | (N − 1)/2 = 414 amostras = 8,625 ms |
| Multiplicações por amostra | 829 (ou 415 aproveitando a simetria dos coeficientes) |
| Ondulação na passagem (0 a 675 Hz) | 0,091 dB pico a pico (limite: 0,5 dB) |
| Atenuação na rejeição (a partir de 825 Hz) | 45,08 dB (mínimo: 45 dB) |
| Máscara atendida | sim |

### Verificação

A resposta em frequência foi calculada com `scipy.signal.freqz` numa grade de 65.536 pontos (passo de
cerca de 0,4 Hz).

- **Ondulação:** é a variação pico a pico do módulo em dB de 0 a 675 Hz.
- **Atenuação:** é o pior ganho, com sinal trocado, a partir de 825 Hz até fs/2.
- **Atraso de grupo:** foi calculado como $\tau_g(\Omega) = -d\theta/d\Omega$ por derivada numérica da
  fase desenrolada e vale 414 amostras em toda a faixa útil, como esperado para fase linear.

![Módulo do FIR sobre a máscara](../figuras/fir_modulo.png)

![Faixa de passagem do FIR](../figuras/fir_passagem.png)

![Fase do FIR](../figuras/fir_fase.png)

![Atraso de grupo do FIR](../figuras/fir_atraso_de_grupo.png)

**Leitura das figuras:** o primeiro lóbulo lateral, em cerca de 830 Hz, encosta na linha de −45 dB, e os
seguintes caem até cerca de −85 dB. A fase é uma reta e o atraso de grupo é constante; ou seja, todas as
componentes do pulso atrasam igualmente e o pulso não é distorcido.

---

## 8. Etapa 5: recepção com o FIR

### Método

1. **Filtragem:** v[n] é filtrado com `scipy.signal.lfilter(h, 1, v)`. A filtragem é causal, aplicada uma
   única vez e devolve o mesmo comprimento do arquivo, como exigem as regras do enunciado.
2. **Demodulação:** o sinal filtrado vai para `demodula(y, atraso)` com atraso = 414.
3. **Saídas:** o texto, os CRCs e os bits são gravados. Como os três CRCs estão corretos, esses bits
   passam a ser a referência da etapa 6 e da validação do IIR.

### Como o atraso foi determinado

- **Pela teoria:** um FIR de fase linear com N coeficientes atrasa todas as frequências em
  (N − 1)/2 = 414 amostras.
- **Pela medição:** os atrasos de 390 a 431 foram testados, e em cada um foi medido o **fator Q** das
  amostras de decisão:

$$
Q = \frac{\text{média}(d)}{\text{desvio padrão}(d)}, \qquad d_m = y[n_m] \cdot (2b_m - 1),
$$

  em que $b_m$ é o bit correto e $d_m$ é a distância da amostra ao limiar, positiva quando a decisão
  acerta. O pico de Q ficou exatamente em **414**, o que confirma a teoria.

O fator Q foi preferido à "abertura do olho" (pior amostra ÷ amplitude média) para escolher o atraso: a
abertura depende de uma única amostra e oscila; num primeiro teste ela apontou 412. O fator Q usa todas as
1584 amostras e é estável. A abertura continua sendo registrada como medida de pior caso.

### Resultado

```
Bloco 1: CRC OK | TI0116 PROJETO FINAL | GRUPO G07 | CODIGO BP3G-NBY9
Bloco 2: CRC OK | TI0116 PROJETO FINAL | GRUPO G07 | CODIGO BP3G-NBY9
Bloco 3: CRC OK | TI0116 PROJETO FINAL | GRUPO G07 | CODIGO BP3G-NBY9
```

| Grandeza | Valor |
|---|---|
| Atraso informado | 414 amostras |
| Atraso com maior fator Q | 414 amostras |
| Fator Q | 13,26 |
| Abertura do olho | 0,65 |

![Escolha do atraso do FIR](../figuras/fir_varredura_de_atraso.png)

![Diagrama de olho após o FIR](../figuras/fir_olho.png)

**Leitura das figuras:** a curva do fator Q tem um pico agudo no atraso teórico. O olho está bem aberto
no instante de decisão, com os traços concentrados em ±1; isso mostra que o FIR rejeitou os vizinhos sem
causar interferência entre símbolos relevante.

---

## 9. Etapa 6: estudo de ordem do FIR

### Método

- **Variação:** a janela de Kaiser (β = 3,975) e o corte (750 Hz) foram mantidos, e variou-se apenas N,
  de 11 a 829, só ímpares (410 filtros).
- **Para cada N:** projetar o filtro, filtrar, demodular com atraso (N − 1)/2 e registrar a BER (em
  relação aos bits de referência), o estado dos três CRCs, o fator Q e a atenuação a partir de 825 Hz.
- **Menor N que funciona:** é o menor N a partir do qual *todos* os N maiores também recuperam os três
  blocos. Isso evita escolher um acerto isolado abaixo do ponto de falha.

### Resultado

| | N | BER | CRCs | Fator Q | Atenuação a partir de 825 Hz | Atraso |
|---|---|---|---|---|---|---|
| Ponto de falha | 127 | 0,063 % (1 bit em 1584) | falha | 2,77 | 8,4 dB | 1,31 ms |
| **Menor que funciona** | **129** | 0 | ok | 2,87 | 8,4 dB | 1,33 ms |
| Adotado | 829 | 0 | ok | 13,26 | 45,1 dB | 8,625 ms |

![Taxa de erro de bit em função de N](../figuras/fir_ber_por_n.png)

![Qualidade das amostras de decisão em função de N](../figuras/fir_fator_q_por_n.png)

### Interpretação

- **Ponto de falha com um único bit errado.** Em N = 127 apenas um bit erra, o suficiente para derrubar
  um CRC.
- **O FIR mínimo viola a máscara nos dois lados e ainda funciona.** Ele tem 8,4 dB de atenuação em 825 Hz
  (a máscara pede 45) e cerca de 4,2 dB de ondulação na passagem (a máscara permite 0,5).
- **Por que funciona mesmo assim:** a energia dos vizinhos transladados fica concentrada entre 1000 e
  2000 Hz, não na borda de 825 Hz. No filtro de N = 129, a atenuação chega a 16,7 dB a partir de 1000 Hz
  e a 35,8 dB a partir de 1200 Hz. Além disso, o CRC só exige que o *sinal* de cada amostra esteja certo,
  não que o pulso chegue perfeito.
- **O fator Q satura em cerca de 13 a partir de N ≈ 300.** Daí em diante a qualidade é limitada pelo ruído
  dentro da própria banda, e não mais pelos vizinhos; aumentar o filtro não melhora a recepção.

---

## 10. Subsídios para a etapa 7

### Números do lado FIR para a tabela comparativa

| Critério | FIR adotado | FIR mínimo |
|---|---|---|
| Coeficientes | 829 | 129 |
| Multiplicações por amostra | 829 (415 com simetria) | 129 (65 com simetria) |
| Atraso | 414 amostras = 8,625 ms | 64 amostras = 1,33 ms |
| Forma do atraso de grupo na faixa do sinal | constante (fase linear) | constante (fase linear) |
| Fator Q | 13,26 | 2,87 |
| Margem até o ponto de falha | 6,4× em coeficientes | — |

### A máscara foi conservadora?

**Sim, bastante.** O FIR mínimo que recupera os três blocos (N = 129) atende só cerca de 8 dB dos 45 dB de
atenuação e tem cerca de 4 dB de ondulação, contra 0,5 dB permitidos. A máscara foi definida pelo pior
caso (rejeição total a partir da borda do vizinho), mas a recepção depende da energia *integrada* do
vizinho que atravessa o filtro, e essa energia fica longe da borda. Além disso, uma decisão BPSK tolera
bastante distorção antes de errar o sinal da amostra.

A margem extra do FIR adotado não é desperdício: ela leva o fator Q de cerca de 3 para cerca de 13. Isso
dá folga contra ruído maior, vizinhos mais fortes ou pequenos erros de sincronismo, que um receptor real
enfrentaria.

### O que comparar com o IIR (Gabriel)

- **Multiplicações:** um IIR elíptico de ordem L em seções de segunda ordem usa cerca de 5 multiplicações
  por seção, ou cerca de 2,5·L por amostra, contra centenas no FIR.
- **Atraso:** espera-se um atraso bem menor no IIR, e ele não sofre com o limite de 431 amostras.
- **Atraso de grupo:** no IIR ele varia na faixa do sinal, com pico perto da borda de 675 Hz. Isso
  distorce o pulso e causa interferência entre símbolos, ao contrário do FIR, em que é constante.
- **Escolha do atraso do IIR:** usar `fator_q_por_atraso` com os bits de `bits_de_referencia.npy`, em
  torno do atraso de grupo medido na faixa útil.

---

## 11. Validação

| Verificação | Resultado |
|---|---|
| `python -m pytest` | 57 testes passaram (incluindo os do ramo IIR e a garantia de que o `main.py` roda todas as etapas) |
| Cobertura do pacote `receptor/` | 89 % (só `graficos.py`, que é estilo visual, fica de fora) |
| `ruff check .` | nenhum aviso (inclui complexidade máxima 5 por função) |
| Execução do zero numa pasta limpa, com ambiente novo e de outro diretório | 11 figuras geradas, texto correto, `resultados.json` idêntico ao do repositório, 4,8 s |

O que os testes cobrem:

- **Cálculos com resposta conhecida:**
  - potência de um cosseno igual a A²/2;
  - vizinho 10× mais forte aparecendo 20 dB acima;
  - atraso puro de 3 amostras com atraso de grupo 3;
  - fator Q igual ao inverso do ruído relativo.
- **Teoria do projeto:**
  - centros após a translação;
  - sobreposição dos vizinhos em 1500 Hz;
  - banda de guarda de 150 Hz;
  - limite N ≤ 863.
- **Projeto do FIR:**
  - fase linear (coeficientes simétricos);
  - N ímpar;
  - máscara atendida;
  - erro explícito quando o limite é pequeno demais.
- **Regras do enunciado:**
  - `demodulador.py` idêntico ao original, conferido por SHA-256 (ignorando a troca de quebra de linha
    que o git faz no Windows);
  - nenhum uso de `filtfilt`, `sosfiltfilt` ou FFT no código.
- **Ponta a ponta:** com os dados reais, o FIR adotado recupera a mensagem com os três CRCs e o código
  BP3G-NBY9.

---

## 12. Decisões de projeto

| Decisão | Motivo |
|---|---|
| Pacote `receptor/` com módulos pequenos, em vez de um `comum.py` | Cada módulo tem uma responsabilidade só e um nome que a descreve (Clean Code) |
| Limite N ≤ 863 calculado a partir das constantes do demodulador | Evita número mágico e se adapta se o arquivo mudar |
| Ondulação medida pico a pico | Critério que vale igualmente para FIR (oscila em torno de 0 dB) e IIR elíptico (entre −rp e 0 dB) |
| N só ímpar | Atraso (N − 1)/2 inteiro, como o demodulador arredonda o atraso |
| Corte no meio da transição (750 Hz) | A janela distribui o erro simetricamente em torno do corte |
| Fator Q para escolher o atraso | Usa todas as amostras; a abertura do olho depende de uma só e oscila |
| Menor N exigindo que todos os maiores funcionem | Evita escolher um acerto isolado abaixo do ponto de falha |
| `resultados.json` com uma seção por etapa | Cada ramo grava a sua seção sem apagar a dos outros |
| Figuras com 16 cm de largura, fonte serifada e vírgula decimal | Prontas para o relatório em padrão ABNT |
| Testes das regras do enunciado | Protegem contra quebra acidental das regras por qualquer integrante |

---

## 13. Pendências e dependências

- **Máscara (etapa 3).** Está fechada e deduzida dos dados. O João usa os números da seção 6 no texto;
  não há código a alterar.
- **Ramo IIR (Gabriel).** Implementado (`docs/programacao2_gabriel.md`); as correções pendentes estão em
  `docs/correcoes_ramo_iir.md`.
- **Etapa 7.** Juntar os números desta seção 10 com os do IIR na tabela comparativa.

---

## 14. Referências

OPPENHEIM, A. V.; SCHAFER, R. W. **Discrete-time signal processing**. 3. ed. Upper Saddle River:
Pearson, 2010. (Método do janelamento, Tabela 7.2 e fórmulas de Kaiser.)

UNIVERSIDADE FEDERAL DO CEARÁ. **TI0116 Sinais e Sistemas: Projeto Final 2026.2**. Receptor de um canal
FDM: projeto de filtro passa-baixas de tempo discreto. Fortaleza, 2026. Enunciado.

VIRTANEN, P. et al. SciPy 1.0: fundamental algorithms for scientific computing in Python. **Nature
Methods**, v. 17, p. 261-272, 2020. (Funções `welch`, `firwin`, `kaiserord`, `kaiser_beta`, `freqz`,
`lfilter`.)

---

## 15. Legendas sugeridas para as figuras

No padrão ABNT, a legenda fica acima da figura e a fonte, abaixo. Para todas:
**Fonte: elaborada pelos autores (2026).**

| Figura | Legenda sugerida |
|---|---|
| `espectro_r.png` | Densidade espectral de potência do sinal recebido r[n]. Em azul, o canal do grupo (6,3 kHz); em cinza, os demais, com a diferença de potência em relação ao canal do grupo. |
| `espectro_v.png` | Espectro de v[n] após a translação. Acima de cada faixa, a potência relativa ao canal do grupo (dB) e a portadora de origem (kHz); "2fc" indica a cópia do canal do grupo em 12,6 kHz. |
| `espectro_v_guarda.png` | Detalhe do espectro de v[n]: o canal do grupo termina em 675 Hz e o vizinho mais próximo começa em 825 Hz, deixando 150 Hz de banda de guarda. |
| `mascara_sobre_espectro.png` | Máscara do filtro sobre o espectro de v[n]: passagem até 675 Hz, rejeição a partir de 825 Hz; em tracejado, o espectro após um filtro que atende à máscara no limite (−45 dB na rejeição). |
| `fir_modulo.png` | Módulo da resposta em frequência do FIR de Kaiser (N = 829) e borda da máscara na rejeição (−45 dB a partir de 825 Hz). |
| `fir_passagem.png` | Faixa de passagem do FIR ampliada: a ondulação (0,09 dB pico a pico) fica dentro dos limites de ±0,25 dB. |
| `fir_fase.png` | Fase desenrolada do FIR: uma reta, característica de fase linear. |
| `fir_atraso_de_grupo.png` | Atraso de grupo do FIR, constante em (N − 1)/2 = 414 amostras na faixa útil. |
| `fir_varredura_de_atraso.png` | Fator Q das amostras de decisão em função do atraso informado ao demodulador; o máximo coincide com o atraso teórico de 414 amostras. |
| `fir_olho.png` | Diagrama de olho do sinal filtrado pelo FIR, normalizado pela amplitude média, com o instante de decisão marcado. |
| `fir_ber_por_n.png` | Taxa de erro de bit em função do número de coeficientes do FIR; a partir de N = 129 os três blocos são recuperados sem erro. |
| `fir_fator_q_por_n.png` | Fator Q em função de N, com o FIR mínimo (N = 129) e o adotado (N = 829) marcados; a qualidade satura a partir de N ≈ 300. |
