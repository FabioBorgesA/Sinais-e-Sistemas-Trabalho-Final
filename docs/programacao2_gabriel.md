# Programação 2: projeto e recepção com filtro IIR

**Projeto Final TI0116 Sinais e Sistemas (UFC, 2026.2)**, grupo **G07**, responsável: Gabriel.

Este documento descreve o ramo IIR, sua conexão com a recepção compartilhada e os resultados para
comparação com o FIR. A máscara definida na etapa 3 está centralizada em `receptor/mascara.py` e é
compartilhada pelos dois filtros.

---

## Sumário

1. [Objetivo e lugar no projeto](#1-objetivo-e-lugar-no-projeto)
2. [Como executar](#2-como-executar)
3. [Arquivos do ramo IIR](#3-arquivos-do-ramo-iir)
4. [Etapa 4b: projeto e resposta do filtro](#4-etapa-4b-projeto-e-resposta-do-filtro)
5. [Etapa 5: recepção com o IIR](#5-etapa-5-recepção-com-o-iir)
6. [Etapa 6: estudo da ordem](#6-etapa-6-estudo-da-ordem)
7. [Resultados obtidos](#7-resultados-obtidos)
8. [Saídas geradas](#8-saídas-geradas)
9. [Informações para a comparação com o FIR](#9-informações-para-a-comparação-com-o-fir)
10. [Decisões importantes](#10-decisões-importantes)
11. [Validação](#11-validação)

---

## 1. Objetivo e lugar no projeto

O sinal recebido contém vários canais FDM. Depois da translação para a banda base, o canal do grupo
fica centrado em 0 Hz e deve ser preservado; os canais vizinhos aparecem afastados dele. O filtro
passa-baixas remove essas interferências antes de o sinal chegar ao demodulador BPSK.

O FIR e o IIR fazem a mesma tarefa de recepção, mas têm comportamentos diferentes:

- o FIR adotado tem fase linear e atraso constante, mas usa muitos coeficientes;
- o IIR pode atender à máscara com uma ordem muito menor, mas seu atraso de grupo varia com a
  frequência. Por isso, o atraso informado ao demodulador precisa ser medido para a recepção.

O ramo IIR implementa as etapas 4b, 5 e 6 do enunciado:

| Etapa | O que o ramo IIR faz |
|---|---|
| 4b | Projeta o filtro, confere a máscara e mostra módulo, fase e atraso de grupo. |
| 5 | Filtra o sinal uma única vez, demodula, verifica os CRCs e compara os bits com a referência FIR. |
| 6 | Testa ordens menores e identifica a menor que recupera corretamente os três blocos. |

A etapa 7 usa os resultados dos dois ramos para a comparação FIR × IIR. Este documento registra os
números do IIR; a análise conjunta deve considerar também os resultados em
`docs/programacao1_fabio.md`.

## 2. Como executar

Na raiz do projeto:

```bash
python main.py
```

O `main.py` roda o fluxo na ordem necessária: projeta os filtros, executa a recepção FIR para gerar
`bits_de_referencia.npy`, executa a recepção IIR e, por fim, estuda as ordens dos dois filtros.

Também é possível executar cada etapa IIR separadamente:

```bash
python etapa4b_projeto_iir.py
python etapa5_recepcao_iir.py
python etapa6_estudo_de_ordem_iir.py
```

As etapas 5 e 6 precisam que a recepção FIR tenha gerado `bits_de_referencia.npy`; a ausência do
arquivo é informada explicitamente.

Para validar o projeto:

```bash
python -m pytest
python -m ruff check .
```

## 3. Arquivos do ramo IIR

| Arquivo | Responsabilidade |
|---|---|
| `receptor/iir.py` | Representa e projeta o elíptico em SOS, aplica a filtragem causal e calcula as ordens mínimas das famílias. |
| `etapa4b_projeto_iir.py` | Executa o projeto, verifica a máscara, desenha as respostas e registra os resultados da etapa 4b. |
| `etapa5_recepcao_iir.py` | Filtra, calibra o atraso, recebe o sinal e registra os resultados da etapa 5. |
| `receptor/calibracao_de_atraso.py` | Calcula o atraso de grupo médio de 0 a 300 Hz e escolhe o atraso de maior fator Q (usado nas etapas 5 e 6). |
| `etapa6_estudo_de_ordem_iir.py` | Mede o desempenho das ordens reduzidas e registra os resultados da etapa 6. |
| `receptor/mascara.py` | Define as bordas e os limites usados no projeto e na verificação do filtro. |
| `receptor/resposta.py` | Calcula módulo, fase e atraso de grupo; verifica ondulação e atenuação para FIR e IIR. |
| `receptor/recepcao.py` | Chama o demodulador existente e calcula CRCs, BER e fator Q. |
| `receptor/estudo_de_ordem.py` | Reúne as métricas de cada ordem e determina o ponto mínimo funcional. |
| `receptor/resultados.py` | Grava cada etapa em sua própria seção de `resultados.json`. |
| `main.py` | Insere as três etapas IIR no fluxo completo do projeto. |
| `testes/test_iir.py` e `testes/test_projeto.py` | Verificam o projeto, a filtragem e a recuperação com os dados do grupo. |

O demodulador fornecido pelo professor não é alterado. O IIR passa o sinal filtrado e o atraso
escolhido para a interface de recepção já usada pelo ramo FIR.

## 4. Etapa 4b: projeto e resposta do filtro

### Máscara usada

O projeto usa a máscara compartilhada com o FIR:

| Grandeza | Valor | Interpretação |
|---|---:|---|
| Fim da passagem | 675 Hz | Preserva a banda do canal do grupo. |
| Início da rejeição | 825 Hz | Começa a rejeição do vizinho transladado mais próximo. |
| Ondulação máxima na passagem | 0,5 dB pico a pico | Limita a variação do módulo na passagem. |
| Atenuação mínima na rejeição | 45 dB | Limita o ganho na faixa de rejeição. |

A largura da transição é 150 Hz. Os quatro valores estão centralizados em `MASCARA`, e a etapa 3
deduz e confere essa especificação a partir dos dados do grupo.

### Como o filtro é calculado

1. `receptor/iir.py` normaliza as bordas da máscara pela frequência de Nyquist, que é metade da taxa
   de amostragem.
2. `ellipord` calcula a menor ordem que atende à ondulação e à atenuação especificadas e determina a
   frequência de corte apropriada.
3. `ellip` constrói o passa-baixas elíptico na forma de seções de segunda ordem (**SOS**).
4. O objeto `FiltroIIR` guarda as seções, a ordem e os parâmetros do projeto. Seu método `filtrar`
   aplica `scipy.signal.sosfilt`, que é causal e mantém o comprimento do sinal.

As SOS representam uma cascata de seções de segunda ordem, em vez de um único polinômio de ordem
alta. Essa representação é a usada tanto no cálculo da resposta (`sosfreqz`) quanto na filtragem.

O projeto também calcula a menor ordem para quatro famílias — Butterworth, Chebyshev I, Chebyshev II
e elíptica — usando a mesma máscara. Com os parâmetros atuais, as ordens calculadas são 32, 11, 11 e
6, respectivamente. O filtro adotado é o elíptico de ordem 6. O projeto usa os 0,5 dB completos da
máscara, sem folga adicional; a ondulação é, por construção, colocada no limite especificado.

### Verificação da resposta e figuras

`receptor/resposta.py` calcula a resposta em frequência numa grade de `2**16` pontos. A partir dela,
o projeto:

- calcula o módulo em dB e mede a ondulação pico a pico até 675 Hz;
- mede a atenuação pelo pior ganho a partir de 825 Hz;
- desenrola a fase;
- calcula numericamente o atraso de grupo, $\tau_g(\Omega) = -d\theta/d\Omega$;
- compara os valores de ondulação e atenuação com a máscara.

Se o filtro adotado não atender à máscara, a etapa interrompe a execução com um erro, em vez de
registrar um projeto como se fosse válido. As quatro figuras da etapa são `iir_modulo.png`,
`iir_passagem.png`, `iir_fase.png` e `iir_atraso_grupo.png`.

## 5. Etapa 5: recepção com o IIR

### Dados de referência

Os bits de `bits_de_referencia.npy` são obtidos pela recepção FIR, cuja saída tem os três CRCs
corretos. A referência permite medir a BER do IIR bit a bit; os CRCs também são verificados
independentemente. Assim, a comparação não depende apenas de o texto parecer legível.

### Filtragem e escolha do atraso

1. O sinal já transladado para a banda base é filtrado uma única vez com o IIR causal.
2. O atraso de grupo médio é calculado na faixa de 0 a 300 Hz, que fica dentro da banda útil do
   canal. Esse valor fornece um centro inicial para a busca.
3. O código testa atrasos inteiros numa janela de 24 amostras para cada lado do centro. A busca é
   limitada pelo maior atraso que o arquivo e o demodulador suportam; para os dados atuais, o atraso
   máximo permitido é 431 amostras.
4. Para cada candidato, calcula-se o fator Q das amostras de decisão em relação aos bits de
   referência. O atraso escolhido é o candidato com o maior fator Q.
5. O sinal filtrado e esse atraso são passados à função de recepção compartilhada. Ela devolve os
   bits, os textos recuperados e o estado dos CRCs.

Não se aplica `filtfilt` nem se filtra o sinal repetidamente durante a busca do atraso. A busca
avalia diferentes índices de amostragem do mesmo sinal filtrado.

### Resultado

Com os dados atuais do grupo G07, o atraso de grupo médio de 0 a 300 Hz é 40,939 amostras e o atraso
escolhido é 41 amostras. Os três blocos passam no CRC, o texto recuperado contém o código
`BP3G-NBY9` e a BER comparada com os bits do FIR é zero.

O texto IIR e os estados dos CRCs ficam registrados na seção `recepcao_iir` de `resultados.json` e
são apresentados no terminal. `texto_decodificado.txt` é o arquivo de texto gerado pela etapa de
recepção FIR.

## 6. Etapa 6: estudo da ordem

O estudo testa, em ordem decrescente, as ordens de 6 a 1, mantendo a frequência de corte normalizada
e as especificações do projeto nominal. Para cada ordem testada, o código:

1. constrói uma versão elíptica de ordem menor;
2. calcula a resposta e verifica a máscara;
3. filtra o sinal causalmente uma vez;
4. repete a calibração do atraso para aquela ordem;
5. mede BER, fator Q e resultado dos três CRCs contra a referência FIR.

A definição de **ordem mínima funcional** é a menor ordem para a qual todos os valores testados a
partir dela também recuperam os três blocos. Isso evita classificar como mínimo um acerto isolado
abaixo do ponto de falha.

O atraso de cada ordem é recalibrado maximizando o fator Q das amostras de decisão contra os bits
de referência do FIR. Isso difere do FIR, cujo atraso é teórico e vale $(N - 1)/2$.

Com a máscara e os dados atuais, a ordem mínima funcional é 4; a ordem 3 é o primeiro ponto de
falha. A ordem 6 continua sendo a ordem adotada pelo projeto, porque é a menor das famílias
comparadas que atende à máscara atual. Portanto, “ordem mínima funcional” significa que a recepção
recupera os blocos, não que essa ordem necessariamente satisfaça todos os limites da máscara.

## 7. Resultados obtidos

Valores registrados na execução atual em `resultados.json`:

| Item | Resultado |
|---|---:|
| Família e ordem adotadas | Elíptica, ordem 6 |
| Seções SOS | 3 |
| Multiplicações por amostra | 15 |
| Ondulação na passagem | 0,500 dB |
| Atenuação na rejeição | 45,00 dB |
| Máscara atendida pelo projeto adotado | Sim |
| Atraso médio de grupo em 0–300 Hz | 40,939 amostras |
| Atraso escolhido para a recepção | 41 amostras (0,854 ms) |
| CRCs corretos | 3 de 3 |
| BER contra a referência FIR | 0 |
| Menor ordem funcional | 4 |
| Primeira ordem abaixo do mínimo que falha | 3 |
| Margem de ordem adotada sobre a mínima (6/4) | 1,5× |
| Fator Q do IIR adotado / FIR adotado | 8,504 / 13,258 |
| Atenuação da ordem 5 | 23,90 dB (não atende aos 45 dB da máscara) |

O atraso de grupo cresce de aproximadamente 35 amostras em baixas frequências para cerca de 336
amostras até 675 Hz, com pico de aproximadamente 344 perto de 680 Hz, junto à borda da passagem.
Essa variação é o principal compromisso de fase do IIR. Embora o IIR recupere os bits do FIR com
BER zero, seu fator Q de 8,5 é inferior aos 13,3 do FIR, indicando amostras de decisão menos
robustas e um olho mais fechado. A ordem 5 tem fator Q maior (11,0) que a ordem 6 (8,5): o aumento
da ordem eleva o pico de atraso na borda e a interferência entre símbolos. A ordem 6 é adotada
porque a ordem 5 não atende à máscara, com apenas 23,9 dB de atenuação na rejeição.

A margem de ordem segue o mesmo critério do FIR: razão entre o filtro adotado e o mínimo funcional
(6/4 = 1,5×), não a diferença entre as ordens.

Esses resultados dependem dos dados G07 e da máscara atualmente configurada. Se os dados ou a
máscara mudarem, `resultados.json` e as figuras devem ser gerados novamente antes de atualizar o
relatório.

## 8. Saídas geradas

| Etapa | Arquivo | Conteúdo |
|---|---|---|
| 4b | `figuras/iir_modulo.png` | Módulo em dB e limites da máscara. |
| 4b | `figuras/iir_passagem.png` | Detalhe da ondulação na passagem. |
| 4b | `figuras/iir_fase.png` | Fase desenrolada do IIR. |
| 4b | `figuras/iir_atraso_grupo.png` | Atraso de grupo ao longo da frequência. |
| 5 | `figuras/iir_varredura_de_atraso.png` | Fator Q por atraso candidato e atraso escolhido. |
| 6 | `figuras/iir_ber_ordem.png` | BER por ordem e indicação do mínimo funcional e da ordem adotada. |
| 6 | `figuras/iir_fator_q_por_ordem.png` | Fator Q por ordem. |
| Todas | `resultados.json` | Números e caminhos das figuras, separados nas seções `projeto_iir`, `recepcao_iir` e `estudo_de_ordem_iir`. |

## 9. Informações para a comparação com o FIR

| Critério | IIR adotado | FIR adotado |
|---|---|---|
| Estrutura | Elíptica, ordem 6, 3 seções SOS | Kaiser, 829 coeficientes |
| Multiplicações por amostra | 15 | 829, ou 415 explorando simetria |
| Atraso usado na recepção | 41 amostras (0,85 ms) | 414 amostras (8,62 ms) |
| Atraso de grupo | ~35–336 amostras na passagem; pico ~344 junto à borda | Constante na faixa útil por ter fase linear |
| Fator Q | 8,5 | 13,3 |
| Recuperação dos blocos | 3 CRCs corretos; BER zero contra FIR | 3 CRCs corretos |
| BER do IIR contra os bits FIR | 0 | Referência da comparação |

O IIR adotado exige muito menos multiplicações e tem atraso menor, mas o fator Q mais baixo mostra
que a abertura do olho é menor. Seu atraso de grupo não é constante, então as 41 amostras são uma
escolha de amostragem para o demodulador, não um atraso uniforme de todas as componentes do sinal.
Para a etapa 7, a comparação deve incluir esse compromisso entre custo, atraso e resposta de fase,
além de confirmar que os dois filtros recuperam o mesmo conteúdo.

## 10. Decisões importantes

| Decisão | Motivo |
|---|---|
| Usar a forma SOS | Representa o filtro como uma cascata de seções de segunda ordem para projeto, resposta e aplicação. |
| Usar `sosfilt` | Faz filtragem causal e de uma passagem, mantendo o tamanho do sinal. |
| Compartilhar máscara e resposta com o FIR | Garante que os dois ramos usem os mesmos critérios de passagem e rejeição. |
| Escolher atraso pelo maior fator Q | Compara os candidatos usando as amostras de decisão e os bits corretos de referência. |
| Recalibrar o atraso em cada ordem | A resposta de fase e o atraso de grupo mudam quando a ordem muda. |
| Distinguir ordem funcional de ordem que atende à máscara | A recuperação dos CRCs e a especificação de resposta são critérios diferentes. |
| Registrar cada etapa separadamente | As seções IIR são atualizadas sem apagar os resultados FIR em `resultados.json`. |

## 11. Validação

Os testes do ramo IIR verificam que:

- o projeto nominal tem ordem 6, três seções SOS e atende à máscara configurada;
- a filtragem causal preserva o comprimento do sinal;
- uma ordem reduzida mantém a frequência de corte nominal;
- as ordens calculadas para as quatro famílias são inteiras;
- com os dados reais, o IIR recupera os três blocos e seus bits são iguais aos da recepção FIR.

Na validação do projeto, `python -m pytest` passou com 47 testes, `ruff check .` passou e
`python main.py` concluiu todas as etapas. Esses resultados validam a versão e os dados usados nessa
execução; repita os comandos após alterações na máscara, no código ou nos dados.
