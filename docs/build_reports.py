"""Gera o relatório e o artigo em HTML, com as tabelas desenhadas por JavaScript."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT.parent / "web" / "public" / "results.json").read_text(encoding="utf-8"))

CSS = """
@page { size: A4; margin: 3cm 2cm 2cm 3cm;
  @bottom-right { content: counter(page); font-family: "Times New Roman", Times, serif; font-size: 10pt; } }
html { font-family: "Times New Roman", Times, serif; font-size: 12pt; }
body { margin: 0; color: #000; line-height: 1.5; text-align: justify; }
h1 { font-size: 12pt; font-weight: bold; text-transform: uppercase; text-align: left; margin: 24pt 0 12pt; }
h2 { font-size: 12pt; font-weight: bold; text-align: left; margin: 18pt 0 12pt; }
p { margin: 0 0 12pt; }
.center, .caption { text-align: center; }
.caption { font-size: 10pt; margin: 12pt 0 6pt; }
table { width: 100%; border-collapse: collapse; font-size: 10pt; line-height: 1.15; margin: 0 0 6pt; }
th, td { border: 1px solid #000; padding: 3pt 5pt; vertical-align: top; text-align: left; }
img { width: 100%; margin: 6pt 0; }
.refs p { margin: 0 0 12pt; text-align: left; }
.kw { margin-top: 0; }
"""

REFS = """
<div class="refs">
<p>ASSOCIAÇÃO BRASILEIRA DE NORMAS TÉCNICAS. <strong>NBR 10520</strong>: informação e documentação — citações em documentos — apresentação. Rio de Janeiro: ABNT, 2002.</p>
<p>ASSOCIAÇÃO BRASILEIRA DE NORMAS TÉCNICAS. <strong>NBR 14724</strong>: informação e documentação — trabalhos acadêmicos — apresentação. Rio de Janeiro: ABNT, 2011.</p>
<p>ASSOCIAÇÃO BRASILEIRA DE NORMAS TÉCNICAS. <strong>NBR 6023</strong>: informação e documentação — referências — elaboração. Rio de Janeiro: ABNT, 2018.</p>
<p>CANO, Estefanía; FITZGERALD, Derry; LIUTKUS, Antoine; PLUMBLEY, Mark D.; STÖTER, Fabian-Robert. Musical source separation: an introduction. <strong>IEEE Signal Processing Magazine</strong>, v. 36, n. 1, p. 31-40, jan. 2019.</p>
<p>DÉFOSSEZ, Alexandre. Hybrid spectrogram and waveform source separation. <strong>arXiv</strong>:2111.03600, 2021. Disponível em: https://arxiv.org/abs/2111.03600. Acesso em: 17 dez. 2026.</p>
<p>DÉFOSSEZ, Alexandre; USUNIER, Nicolas; BOTTOU, Léon; BACH, Francis. Music source separation in the waveform domain. <strong>arXiv</strong>:1911.13254, 2019. Disponível em: https://arxiv.org/abs/1911.13254. Acesso em: 17 dez. 2026.</p>
<p>HENNEQUIN, Romain; KHLIF, Anis; VOITURET, Felix; MOUSSALLAM, Manuel. Spleeter: a fast and efficient music source separation tool with pre-trained models. <strong>Journal of Open Source Software</strong>, v. 5, n. 50, p. 2154, 2020.</p>
<p>LE ROUX, Jonathan; WISDOM, Scott; ERDOGAN, Hakan; HERSHEY, John R. SDR — half-baked or well done? In: IEEE INTERNATIONAL CONFERENCE ON ACOUSTICS, SPEECH AND SIGNAL PROCESSING, 2019, Brighton. <strong>Proceedings</strong> [...]. Brighton: IEEE, 2019. p. 626-630.</p>
<p>MITSUFUJI, Yuki; FABBRO, Giorgio; UHLICH, Stefan; STÖTER, Fabian-Robert; DÉFOSSEZ, Alexandre; KIM, Minseok; CHOI, Woosung; YU, Chin-Yun; CHEUK, Kin-Wai. Music Demixing Challenge 2021. <strong>Frontiers in Signal Processing</strong>, v. 1, 808395, 2022. Disponível em: https://doi.org/10.3389/frsip.2021.808395. Acesso em: 17 dez. 2026.</p>
<p>RAFII, Zafar; LIUTKUS, Antoine; STÖTER, Fabian-Robert; MIMILAKIS, Stylianos Ioannis; BITTNER, Rachel. MUSDB18: a corpus for music separation. 2017. Disponível em: https://doi.org/10.5281/zenodo.1117372. Acesso em: 17 dez. 2026.</p>
<p>ROUARD, Simon; MASSA, Francisco; DÉFOSSEZ, Alexandre. Hybrid transformers for music source separation. <strong>arXiv</strong>:2211.08553, 2022. Disponível em: https://arxiv.org/abs/2211.08553. Acesso em: 17 dez. 2026.</p>
<p>STÖTER, Fabian-Robert; UHLICH, Stefan; LIUTKUS, Antoine; MITSUFUJI, Yuki. Open-Unmix: a reference implementation for music source separation. <strong>Journal of Open Source Software</strong>, v. 4, n. 41, p. 1667, 2019.</p>
<p>VINCENT, Emmanuel; GRIBONVAL, Rémi; FÉVOTTE, Cédric. Performance measurement in blind audio source separation. <strong>IEEE Transactions on Audio, Speech, and Language Processing</strong>, v. 14, n. 4, p. 1462-1469, 2006.</p>
</div>
"""

JS = r"""
<script>
const RESULTS = __DATA__;
const STEM = [
  ["drums", "Bateria"],
  ["bass", "Baixo"],
  ["other", "Outros"],
  ["vocals", "Voz"]
];
const USE = {
  utilizavel: "Utilizável",
  utilizavel_com_edicao: "Utilizável com edição",
  quebra: "Quebra",
  nao_se_aplica: "Não se aplica"
};
function cell(value, suffix) {
  if (value === null || value === undefined) return "—";
  return Number(value).toFixed(3).replace(".", ",") + (suffix || "");
}
function rowCells(score) {
  return "<td>" + cell(score.si_sdr, " dB") + "</td><td>" + cell(score.sub_error_db, " dB") + "</td><td>" + cell(score.onset_corr) + "</td><td>" + USE[score.utilidade] + "</td>";
}
function fillClip(id, clip) {
  const body = document.getElementById(id);
  if (!body) return;
  body.innerHTML = STEM.map(function (item) {
    return "<tr><td>" + item[1] + "</td>" + rowCells(clip.metrics.stems[item[0]]) + "</tr>";
  }).join("");
}
function fillGrade() {
  const body = document.getElementById("grade-body");
  if (!body) return;
  body.innerHTML = RESULTS.configs.map(function (row) {
    const mark = row.shifts === RESULTS.winner.shifts && row.overlap === RESULTS.winner.overlap ? "Sim" : "Não";
    return "<tr><td>" + row.shifts + "</td><td>" + String(row.overlap).replace(".", ",") + "</td><td>" + cell(row.mean_si_sdr, " dB") + "</td><td>" + cell(row.mean_sub_error_db, " dB") + "</td><td>" + cell(row.mean_onset_corr) + "</td><td>" + mark + "</td></tr>";
  }).join("");
}
fillGrade();
RESULTS.clips.forEach(function (clip) { fillClip("tb-" + clip.id, clip); });
fillClip("tb-dino", RESULTS.en_den_dino);
</script>
"""


def page(title: str, body: str) -> str:
    data = json.dumps(DATA, ensure_ascii=False)
    script = JS.replace("__DATA__", data)
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8" />
<title>{title}</title>
<style>{CSS}</style>
</head>
<body>
{body}
{REFS}
{script}
</body>
</html>
"""


def table(table_id: str, caption: str) -> str:
    return f"""
<p class="caption">{caption}</p>
<table>
<thead><tr><th>Stem</th><th>SI-SDR</th><th>Erro abaixo de 80 Hz</th><th>Correlação de onset</th><th>Uso na mix</th></tr></thead>
<tbody id="{table_id}"></tbody>
</table>
<p>Fonte: protocolo computacional deste trabalho (2026).</p>
"""


def article() -> str:
    w = DATA["winner"]
    dino = DATA["en_den_dino"]
    body = f"""
<p class="center"><strong>LIMITES DA SEPARAÇÃO AUTOMÁTICA DE STEMS COMO FERRAMENTA DE PRODUÇÃO EM MÚSICA ELETRÔNICA</strong></p>
<p class="center">Arthur Moura Barbosa</p>
<p class="center">Pós-graduação lato sensu em Produção Musical — Faculdade Central de Minas</p>
<p><strong>Resumo</strong></p>
<p>A separação automática de stems passou a ocupar, na produção de música eletrônica, o lugar de quem não tem a sessão original. O artigo revisa a literatura da tarefa de quatro stems e confronta essa leitura com uma ilustração computacional reprodutível. O modelo aberto é o HT Demucs. A grade tem quatro configurações. O corpus controlado tem seis clipes de dez segundos, com mistura igual à soma dos stems. Um trecho de vinte segundos de En Den Dino, com stems alinhados e sem vocal, entra depois da escolha. O critério de uso é operacional: SI-SDR igual ou superior a 8 dB indica uso com correção leve; de 4 dB até menos de 8 dB indica uso com edição; abaixo de 4 dB indica quebra. Nenhuma configuração cumpriu o teto médio de 8 dB no erro de energia abaixo de 80 Hz. A vencedora, com dois deslocamentos e sobreposição de 0,25, ficou com SI-SDR médio de {str(w['mean_si_sdr']).replace('.', ',')} dB. Essa média é enganosa. Bateria e baixo ficam, no corpus, entre cerca de 14 dB e 17 dB, salvo o baixo mascarado por síntese na mesma região, que cai a 0,843 dB. Harmonia e voz sintética quebram. A cauda de reverberação não permanece no vocal. Em En Den Dino, a bateria chega a 27,018 dB e o baixo a 12,299 dB; as strings, tratadas como o stem “other”, caem a −40,335 dB. O texto conclui que a ferramenta serve para recuperar bateria e baixo de um arranjo eletrônico limpo e deixa de servir quando a harmonia, a voz fora do timbre de canto ou a cauda reverberada é o alvo.</p>
<p class="kw"><strong>Palavras-chave:</strong> Separação de stems. Música eletrônica. Demucs. SI-SDR. Mixagem.</p>

<h1>1 Introdução</h1>
<p>Produzir música eletrônica é, em larga medida, decidir o que fica junto e o que precisa voltar a ser separado. O loop chega misturado. A referência chega masterizada. O vocal de um remix chega com sala, delay e uma cadeia que ninguém documentou. O produtor que precisa de um kick para o sidechain, de um baixo para reafinar ou de uma harmonia para abrir espaço não tem, nesses casos, o multitrack. Durante anos a solução de estúdio foi indireta: equalização estreita, gate, recorte manual e impressão de que o resto da fonte podia ser ignorado. A separação automática oferece outra promessa. De uma mistura estéreo, estima grupos que o estúdio chama de stems.</p>
<p>O nome stem, aqui, segue o uso dos conjuntos de avaliação, não o uso solto de “stem” para qualquer bounce. São quatro grupos: bateria, baixo, os demais instrumentos e voz. Cano et al. (2019) observam que a definição prática de fonte já é essa, relaxada. O alvo não é cada microfone. É um grupo com comportamento parecido. Essa definição cabe na música eletrônica, em que o kick, o baixo, o tapete harmônico e a voz são exatamente as peças que se reequilibram.</p>
<p>A promessa comercial trata a estimativa como se fosse a sessão. A literatura trata a estimativa como estimativa. Cano et al. (2019) lembram que rebalancear, suprimir ou reposicionar uma fonte é simples quando os canais existem, e deixa de ser simples quando só existe a mistura, em geral já filtrada e reverberada. Stöter et al. (2019) listam os usos que interessam ao estúdio: remix, reabertura do panorama, upmix e extração, do karaokê ao sample. O mesmo texto registra o limite material. A música comercial está sob direito autoral e o stem original é ativo de gravadora. A avaliação aberta depende de quem cedeu o multitrack. O produtor aplica o modelo justamente onde esse multitrack não existe.</p>
<p>Há ainda um problema de medida. Vincent, Gribonval e Févotte (2006) separam a distorção em interferência, artefato e erro de filtragem. Le Roux et al. (2019, p. 626-630) mostram que o SDR mais difundido, o do BSS Eval, foi usado além do que o cálculo sustentava na separação de um canal, e formulam o SI-SDR, invariante à escala. Uma diferença de décimos de decibel não sustenta, por si, a troca de uma ferramenta de estúdio. Mitsufuji et al. (2022) relatam 7,328 dB de SDR médio para o Hybrid Demucs no quadro do Music Demixing Challenge treinado só com o MUSDB18-HQ. O número é forte para um teste de faixas reais. Não diz se o subgrave de um kick sobreviveu, se um transiente curto foi preservado, se a cauda de um vocal ficou no vocal ou se duas fontes no mesmo grave podem ser reequilibradas.</p>
<p>O problema deste artigo é esse limite. Em quais etapas da produção de música eletrônica a separação automática permanece utilizável, e em quais condições de transiente, subgrave, reverberação e fase ela deixa de servir à mixagem? O objetivo geral é delimitar esse uso. Os objetivos específicos são reunir o referencial dos modelos abertos e das métricas, descrever um protocolo reprodutível e ler os números por stem, não só pela média.</p>
<p>O método do trabalho é a revisão bibliográfica, como exige o manual da pós-graduação, que não aceita estudo de caso, pesquisa de campo nem relato de experiência. A ilustração computacional entra como confronto resumido com essa leitura. Não há banca de escuta. Não há faixa de terceiros. Os limiares de uso são declarados como critérios do protocolo, não como limiar publicado de uma norma de mixagem.</p>
<p>O artigo segue em três movimentos. A metodologia descreve a revisão e o protocolo. Os resultados sintetizam a literatura e depois leem a grade, os seis clipes e o trecho de En Den Dino. A conclusão responde à pergunta com o que a média esconde e com o que cada etapa de produção pode, de fato, esperar.</p>

<h1>2 Metodologia</h1>
<h2>2.1 Revisão bibliográfica</h2>
<p>O levantamento usou Google Acadêmico, SciELO, o Portal de Periódicos da CAPES e o arXiv. Entrou texto com autoria, data e veículo identificáveis, sobre separação de fontes musicais, métrica de separação ou implementação aberta. Ficou de fora matéria de produto sem método e tutorial sem fonte. A leitura se organizou em três eixos. O primeiro é a definição da tarefa e o que a mistura de estúdio faz com ela. O segundo são os modelos abertos e o conjunto que os compara. O terceiro são as métricas e o cuidado que a média pede. A apresentação segue as NBR 14724, NBR 10520 e NBR 6023 da Associação Brasileira de Normas Técnicas (2002, 2011, 2018): terceira pessoa, fonte Times New Roman 12, margens de 3 cm, 2 cm, 3 cm e 2 cm, entrelinha 1,5, texto justificado, seções em maiúsculas e negrito, sem recuo de parágrafo e sem quebra de página entre seções. Página de citação só entra quando o documento consultado a confirma. O intervalo de páginas de um artigo, na referência, é o intervalo do veículo, não uma página inventada para uma frase.</p>
<h2>2.2 Ilustração computacional</h2>
<p>O corpus controlado foi gerado em Python, a 44,1 kHz, com dez segundos e 124 bpm, em Si bemol, para conversar com a tonalidade do material seguinte. Cada clipe tem quatro stems estéreo. A mistura é a soma. Um único ganho de pico, de 0,89, preserva essa igualdade. Os seis clipes cobrem as etapas da pergunta. O remix denso mantém bateria, baixo, acordes e uma voz sintética ao mesmo tempo. O sample flip fatia um compasso em colcheias e reordena as fatias. O rebalance de loop coloca, no stem de harmonia, uma síntese grave na mesma região do kick e do baixo. O vocal seco é uma sequência de tons com formantes, sem cauda longa. O vocal com reverberação usa a mesma lógica, mas a parte seca cessa por volta de seis segundos e quatorze reflexões seguem até o fim. O clipe de estresse soma um kick com uma cópia atrasada e invertida, um transiente de caixa de cerca de doze milissegundos e um baixo em 40 Hz.</p>
<p>A voz desse corpus não é um canto gravado. É um tom modulado por formantes em 700 Hz, 1.200 Hz e 2.500 Hz. A ressalva importa. Os números de vocal do MUSDB18 e do desafio de 2021 medem canto real. O que este protocolo mede, no stem vocal, é a resposta do modelo a um timbre sintético de produção eletrônica, não a generalização para qualquer acapella.</p>
<p>O modelo é o HT Demucs, pesos públicos descritos por Rouard, Massa e Défossez (2022), inferência em CPU, em blocos de 7,8 segundos. A arquitetura continua a linha aberta que começa na forma de onda (DÉFOSSEZ et al., 2019), passa pelo híbrido de espectrograma e onda (DÉFOSSEZ, 2021) e chega ao transformer híbrido. A grade tem quatro pontos: um ou dois deslocamentos temporais, sobreposição de 0,25 ou de 0,50. A configuração vencedora seria a de maior SI-SDR médio que mantivesse o erro médio de energia abaixo de 80 Hz em até 8 dB e a correlação média de onset em pelo menos 0,35. Se a segunda melhor ficasse a menos de 0,3 dB, ficaria a mais leve. Nenhuma configuração cumpriu o teto de subgrave. O protocolo, como previsto para esse caso, ficou com o maior SI-SDR médio.</p>
<p>O SI-SDR segue a forma invariante à escala de Le Roux et al. (2019): projeta-se a estimativa sobre a referência já centrada e compara-se a energia dessa projeção com a energia do resíduo. O erro abaixo de 80 Hz é o módulo da diferença, em decibéis, entre a energia espectral da referência e a da estimativa nessa banda. A correlação de onset compara o fluxo positivo da energia acima de 1.500 Hz, em quadros de 256 amostras. O vazamento de cauda, só no clipe reverberado, é a razão em decibéis entre a energia dos stems que não são o vocal e a energia do vocal estimado, de 7 a 10 segundos. A correlação entre stems estimados resume o vazamento mútuo. Quando a referência vocal é silêncio, o SI-SDR vocal não se aplica e registra-se o nível do vocal estimado diante da mistura.</p>
<p>Os limiares de uso são do protocolo. SI-SDR igual ou superior a 8 dB: o stem estimado pode seguir na mix com correção leve. De 4 dB até menos de 8 dB: serve como ponto de partida e pede edição. Abaixo de 4 dB: quebra para uso direto. Oito decibéis ficam próximos da ordem de grandeza do SDR médio do Hybrid Demucs no desafio, 7,328 dB (MITSUFUJI et al., 2022). Não são o mesmo número nem a mesma medida. Servem para não chamar de utilizável uma estimativa que a própria literatura consideraria fraca.</p>
<p>En Den Dino entra depois, com a configuração escolhida. Cinco arquivos alinhados, 48 kHz, estéreo, 297,4 segundos: kick, hat, snare, baixo e strings. Não há vocal nem bounce. A bateria de referência é a soma de kick, hat e snare. As strings entram como “other”. O mix é a soma. O trecho de vinte segundos é o de maior energia de kick, localizado por soma acumulada, e começa em 16,94 segundos. Os arquivos longos não entram no repositório. Os mixes de outros artistas que estavam numa pasta à parte também não entram.</p>
<p>A grade foi calculada em ponto flutuante. Os arquivos publicados são PCM de 16 bits. A média de SI-SDR refeita sobre esses arquivos, nos 24 stems do corpus, é 0,386 dB, diante de 0,384 dB da grade. A quantização não muda a leitura.</p>
<p>O protocolo fica reproduzível sem a sessão de ninguém. O corpus é gerado por funções determinísticas, com sementes fixas no ruído dos transientes. Quem repetir a grade no mesmo modelo e nos mesmos quatro pontos deve encontrar a mesma ordenação, ainda que o tempo de CPU mude. Os espectrogramas e os arquivos de áudio da configuração escolhida acompanham o relatório para que a tabela possa ser ouvida, não apenas lida. Ouvir, aqui, é conferência do autor do protocolo. Não é painel de ouvintes e não entra como dado da revisão.</p>

<h1>3 Resultados e discussões</h1>
<h2>3.1 O que a literatura já mede</h2>
<p>A tarefa que o produtor chama de “separar a faixa” é, na literatura, separação de fontes musicais. Cano et al. (2019) situam a dificuldade no número de fontes, na mistura que muda no tempo e no processamento de filtro e de reverberação. Stöter et al. (2019) acrescentam que, durante décadas, não havia solução fechada para muitas fontes num estéreo e que a avaliação só ficou sistemática quando surgiram stems de referência. O MUSDB18, de Rafii et al. (2017), fixou os quatro grupos e cerca de dez horas de música. Mitsufuji et al. (2022) reconhecem o avanço e o viés: pop ocidental e poucas mãos na mixagem. O desafio de 2021 mediu sistemas num conjunto oculto.</p>
<p>Três códigos abertos organizam o uso fora do artigo. Hennequin et al. (2020) fizeram o Spleeter para ser rápido o bastante para quem produz. Stöter et al. (2019) fizeram o Open-Unmix para existir uma referência reprodutível, contra o hábito de cada trabalho comparar-se só ao próprio baseline. Défossez et al. (2019) estimam na forma de onda. Défossez (2021) junta espectrograma e onda. Rouard, Massa e Défossez (2022) acrescentam o transformer. É essa última peça, aberta e já medida no desafio, que o protocolo usa. O número de 7,328 dB vale para faixas reais e para a média dos quatro stems. O restante desta seção pergunta o que essa média faz com cada etapa de produção.</p>
<h2>3.2 A grade</h2>
<p>O quadro abaixo é desenhado a partir do registro da grade. A linha marcada é a escolhida.</p>
<p class="caption">Quadro 1 — Grade do HT Demucs no corpus controlado</p>
<table>
<thead><tr><th>Deslocamentos</th><th>Sobreposição</th><th>SI-SDR médio</th><th>Erro de sub médio</th><th>Onset médio</th><th>Escolhida</th></tr></thead>
<tbody id="grade-body"></tbody>
</table>
<p>Fonte: protocolo computacional deste trabalho (2026).</p>
<p>Dois deslocamentos e sobreposição de 0,25 produziram o maior SI-SDR médio, 0,384 dB, com erro de sub de 10,413 dB e onset de 0,468. Aumentar a sobreposição para 0,50, com os mesmos dois deslocamentos, piorou a média para −0,951 dB. Um deslocamento só ficou em −2,281 dB e −1,201 dB. A folga entre a melhor e a segunda, de mais de 1 dB, ficou acima dos 0,3 dB que mandariam escolher a mais leve. A escolha não foi a mais leve. Foi a melhor média, e mesmo essa média não passou do teto de subgrave. O critério de desempate não chegou a agir.</p>
<p>O número 0,384 dB não deve ser lido como “a separação não funciona”. Ele é a média de 24 estimativas. Bateria e baixo, na maior parte dos clipes, estão acima de 14 dB. Voz sintética está entre −17 dB e −38 dB. A média aritmética de um stem que serve e de um stem que quebra descreve mal os dois. Le Roux et al. (2019) já alertavam para o uso apressado de diferenças pequenas de SDR. Aqui o alerta é outro, e compatível com o deles: uma média única, mesmo bem definida, apaga a decisão que o produtor toma stem por stem.</p>
<p>O erro médio abaixo de 80 Hz, em torno de 10 dB, também é uma média. Nos clipes, o erro de sub da bateria fica entre 0,718 dB e 0,917 dB, e o do baixo, quando ele não está mascarado, fica em torno de 0,8 dB. O erro de 20 dB a 30 dB aparece na harmonia e na voz sintética, isto é, em stems que não deveriam carregar o grave do kick e mesmo assim o recebem, ou que não têm grave de referência e mesmo assim são medidos contra um resíduo. O teto de 8 dB na média, portanto, reprovou a configuração por causa dos stems que já quebram no SI-SDR. Não reprovou o kick. A leitura de produção tem de ser a tabela por stem.</p>
<h2>3.3 Seis condições de produção</h2>
<p>No remix denso, a bateria fica em 16,690 dB e o baixo em 16,851 dB, ambos com onset de bateria em 1,000 e erro de sub abaixo de 0,8 dB. Os dois stems passam do limiar de uso com correção leve. A harmonia fica em 3,375 dB, abaixo de 4 dB, com erro de sub de 28,343 dB: o modelo não devolve o acorde limpo e ainda deposita grave onde o acorde de referência quase não tinha. A voz sintética fica em −31,502 dB, com onset próximo de zero. Para um remix em que o alvo é o kit e o baixo, a estimativa serve. Para um remix em que o alvo é o acorde ou essa voz, a estimativa quebra.</p>
{table('tb-remix_denso', 'Quadro 2 — Remix denso')}
<p>No sample flip, fatiar e reordenar o compasso não derruba a bateria nem o baixo: 14,679 dB e 15,416 dB, ainda acima de 8 dB, com onset de bateria em 0,999. A operação de recorte, neste material, preserva o que a bateria eletrônica tem de periódico. A harmonia fica em 3,620 dB e a voz em −18,449 dB. O flip de um loop de bateria e baixo é a etapa em que a ferramenta mais se aproxima do uso de estúdio. O flip de um acorde ou de um timbre vocal sintético, não.</p>
{table('tb-sample_flip', 'Quadro 3 — Sample flip')}
<p>O rebalance de loop é o caso em que o baixo deixa de servir. Com a síntese grave ocupando a mesma região, o baixo cai de cerca de 16 dB, nos outros clipes, para 0,843 dB, e o onset do baixo cai para 0,213. A bateria ainda segura 14,148 dB. O stem que contém a síntese mascaradora, “other”, cai para −24,837 dB. Separar para reequilibrar duas fontes que dividem o grave não devolve nem o baixo nem a síntese. O kick, mais impulsivo, sobrevive melhor do que o baixo sustentado. É a resposta mais direta da pergunta sobre rebalance: a ferramenta não desfaz um mascaramento grave. Ela preserva o transiente e perde o que é contínuo na mesma banda.</p>
{table('tb-loop_mascarado', 'Quadro 4 — Rebalance de loop')}
<p>A remoção de vocal seco falha no alvo e acerta o acompanhamento rítmico. Bateria e baixo ficam em 16,637 dB e 16,429 dB. A voz sintética fica em −25,720 dB, onset de 0,001. Não há canto nesse clipe, e o resultado não pode ser lido como fracasso universal de extração de voz. Pode ser lido como fracasso diante de um timbre que não é o canto com que o HT Demucs foi treinado no MUSDB18. Quem espera um acapella utilizável a partir de um tom eletrônico, nestas condições, não o obtém. Quem espera que o kit continue utilizável enquanto a voz sintética é rejeitada, obtém.</p>
{table('tb-vocal_seco', 'Quadro 5 — Vocal seco')}
<p>A reverberação torna o fracasso da voz mais específico. O SI-SDR vocal é −17,751 dB, melhor do que o vocal seco e ainda muito abaixo de 4 dB. Entre 7 e 10 segundos, a energia dos outros stems estimados supera a do vocal estimado em 39,567 dB. A cauda não ficou no vocal. Ficou espalhada, ou simplesmente não foi reconhecida como voz. Cano et al. (2019) já apontam a reverberação como um dos motivos pelos quais a mistura de estúdio não é uma soma estática de fontes secas. O número de 39,567 dB é a versão medida desse aviso, neste clipe: usar a separação para “secar” um vocal eletrônico reverberado não devolve a cauda no stem certo. Bateria e baixo seguem acima de 16 dB. O kit não é o que a cauda destrói.</p>
{table('tb-vocal_reverb', 'Quadro 6 — Vocal com reverberação')}
<p>O clipe de estresse foi desenhado para quebrar transiente, subgrave e fase. Não foi o que quebrou. A bateria, com kick parcialmente cancelado e caixa curtíssima, ficou em 16,380 dB, erro de sub de 0,917 dB e onset de 1,000. O baixo em 40 Hz ficou em 16,817 dB, erro de sub de 0,772 dB. O onset do baixo, 0,352, é o mais baixo entre os baixos utilizáveis, no limite do critério médio de 0,35, mas o SI-SDR segue alto. A fase e o sub, neste desenho, não foram o ponto fraco. O ponto fraco continuou sendo a harmonia, em 3,243 dB, e a voz sintética, em −28,790 dB. A hipótese de que o cancelamento de fase e o sub isolado derrubariam o kit não se confirma neste corpus. Confirma-se outra coisa: o modelo, treinado em bateria e baixo reais, reconhece essas duas famílias mesmo quando o grave é extremo e o kick está comb-filtrado. Não reconhece o tapete harmônico sintético com a mesma folga.</p>
{table('tb-estresse', 'Quadro 7 — Estresse de transiente, subgrave e fase')}
<p>A correlação absoluta média entre stems estimados ficou baixa em todos os clipes, entre 0,034 e 0,073. Os stems estimados não são cópias uns dos outros. O erro, quando existe, não é um vazamento grosseiro do mesmo sinal para todos os grupos. É a atribuição errada de uma fonte que o modelo não trata como fonte estável, sobretudo a harmonia e a voz sintética.</p>
<h2>3.4 En Den Dino</h2>
<p>O trecho real alinhado muda a escala, não o desenho. A bateria, soma de kick, hat e snare já isolados na origem, chega a 27,018 dB, com erro de sub de 0,052 dB e onset de 0,999. O baixo chega a 12,299 dB, ainda acima de 8 dB, com onset de 0,990. As strings, único conteúdo do stem “other”, caem para −40,335 dB, onset de 0,024 e erro de sub de 20,571 dB. Não havia vocal de referência. O vocal estimado ficou 55,106 dB abaixo da energia da mistura: o modelo não inventou uma voz alta onde não havia voz. A correlação entre stems estimados foi 0,082.</p>
{table('tb-dino', 'Quadro 8 — En Den Dino, trecho a partir de 16,94 s')}
<p>O resultado conversa com o corpus. Bateria e baixo de um arranjo eletrônico, quando estão de fato separados na origem e a mistura é a soma, voltam com folga. A harmonia de cordas não volta. O número é pior do que o dos acordes sintéticos, que ficavam pouco acima de 3 dB. Em En Den Dino a quebra da harmonia é total para uso de mix. Quem quisesse as strings para um remix não as tem. Quem quisesse o kit e o baixo, tem, e com margem maior do que a do corpus sintético na bateria.</p>
<p>Há um cuidado de leitura. Os stems de En Den Dino já eram arquivos separados. A mistura de teste foi a soma, sem compressão de barramento, sem equalização de master e sem efeito que tornasse a soma não linear. É o caso favorável da literatura: Cano et al. (2019) lembram que a separação fica mais simples quando a mistura não passou por filtro e reverberação não linear. Mesmo nesse caso favorável, o stem harmônico quebrou. O resultado não é um piso pessimista produzido por uma master. É um teto relativo: se as strings já não voltam numa soma limpa, não há motivo para esperar que voltem numa master.</p>
<h2>3.5 O que isso autoriza na mixagem</h2>
<p>A resposta à pergunta, neste protocolo e neste modelo, fica assim. No remix e no sample flip, bateria e baixo estimados passam de 14 dB e podem entrar na mix com correção leve de nível e de equalização. A harmonia não passa de 4 dB no corpus e chega a −40,335 dB nas strings de En Den Dino: não serve como stem de produção. A voz sintética não serve. A voz reverberada também não, e a cauda medida não permanece no vocal. O rebalance de duas fontes graves falha no baixo e na síntese, e preserva o kick. Transiente curto, sub em 40 Hz e cancelamento simples de fase não foram, aqui, o modo de quebra do kit.</p>
<p>Essa leitura não substitui o 7,328 dB de Mitsufuji et al. (2022). Aquele número é média em faixas reais, com canto. Este protocolo mostra a dispersão que a média esconde e o comportamento de um timbre de voz que não é canto. Spleeter e Open-Unmix ficam na revisão como as outras portas abertas da mesma tarefa (HENNEQUIN et al., 2020; STÖTER et al., 2019). Não foram medidos aqui. Trocar de modelo pode mover os números. Não remove a necessidade de ler stem por stem.</p>
<p>Para o estúdio, o guia que sai dos limiares é curto. Bateria eletrônica bem definida: usar. Baixo que não divide o grave com outro som sustentado: usar. Baixo mascarado, harmonia, cordas, voz sintética e cauda de reverberação: não usar o stem estimado como se fosse o arquivo da sessão. Quando o alvo é um desses, a separação não substitui a sessão, o sample original ou uma nova gravação.</p>
<h2>3.6 O stem que a música eletrônica trata como o arranjo</h2>
<p>Há uma assimetria entre o que o modelo aprendeu a separar e o que a produção eletrônica trata como o miolo da faixa. No MUSDB18 e no desafio de 2021, “other” é a classe residual: tudo o que não é bateria, baixo ou voz. Em muita música de canto, essa classe é acompanhamento. Na eletrônica deste protocolo, a classe residual é o arranjo. O acorde do remix, a síntese que mascara o baixo e as strings de En Den Dino são o material harmônico pelo qual a faixa se reconhece. Foi exatamente essa classe que quebrou: pouco acima de 3 dB nos acordes sintéticos e −40,335 dB nas strings.</p>
<p>Bateria e baixo, ao contrário, são classes estáveis. O kick tem ataque, o baixo tem fundamental, e os dois aparecem o tempo todo no material com que o HT Demucs foi treinado. O SI-SDR entre 14 dB e 27 dB diz que o modelo devolve essas famílias com folga bastante para um produtor ajustar nível, equalização e sidechain. A folga não dispensa a escuta. Um onset de 1,000 na bateria sintética e de 0,999 em En Den Dino indica que o contorno de ataque foi preservado; não indica que a polaridade de cada microfone de uma bateria acústica voltaria intacta, porque esse caso não foi medido. O que o número autoriza é usar o grupo “bateria” como um stem de trabalho.</p>
<p>O SI-SDR alto e o erro de sub alto podem coexistir, e a harmonia mostra isso. Um acorde em 3,375 dB ainda tem alguma semelhança global com a referência, mas o erro abaixo de 80 Hz chega a 28,343 dB. A banda grave é uma fatia pequena da energia de um acorde agudo. Errar essa fatia muda pouco o SI-SDR e muda muito a mix, porque o grave estimado no stem harmônico é, na prática, vazamento de kick. Quem soma esse stem de volta num bus sem filtrar o grave reforça o kick onde queria só harmonia. Por isso o protocolo não usa o SI-SDR sozinho. O erro de sub diz se o stem pode entrar num bus sem um filtro passa-altas de proteção.</p>
<p>A comparação com o SDR de 7,328 dB de Mitsufuji et al. (2022) também pede escala. Aquele valor é média de faixas inteiras, com canto, num conjunto oculto, no Hybrid Demucs. Este protocolo mede clipes de dez e vinte segundos, separa a média por stem e inclui um timbre de voz que não é canto. Um vocal de −31,502 dB neste corpus não contradiz um vocal de cerca de 8 dB no desafio. Mede outra fonte. O que se pode transportar de um resultado para o outro é o método: publicar a média sem a tabela por stem esconde a decisão de mixagem. O desafio já mostrava dispersão entre stems. No relato de Mitsufuji et al. (2022), o stem “other” do Hybrid Demucs ficava em 5,193 dB, abaixo da bateria e da voz. A ordem se repete aqui, de forma mais extrema, porque o material harmônico testado está mais longe do acompanhamento de pop com que a classe residual foi aprendida.</p>
<p>O deslocamento temporal da grade cabe na mesma leitura. Passar de um para dois deslocamentos subiu a média de −1,201 dB para 0,384 dB no melhor par de sobreposição. O ganho existe e é menor do que a distância entre a bateria e a voz de um mesmo clipe, que passa de 40 dB no remix denso. Configurar shifts e overlap mexe na média. Não converte um stem quebrado em stem de sessão. A escolha de dois deslocamentos e sobreposição de 0,25 é a melhor desta grade, e continua sendo uma escolha de média. A decisão de usar ou recusar cada arquivo estimado está nos quadros 2 a 8.</p>

<h1>4 Conclusão</h1>
<p>A separação automática de stems, com o HT Demucs e os critérios deste trabalho, permanece utilizável na produção eletrônica quando o alvo é a bateria ou um baixo que ocupa o grave sozinho. Deixa de servir quando o alvo é a harmonia, uma voz que não tem o timbre de canto com que os modelos abertos foram medidos, a cauda de uma reverberação ou o rebalance de duas fontes na mesma região grave. Transiente, subgrave isolado e um cancelamento simples de fase não foram suficientes para derrubar o kit neste corpus.</p>
<p>A média de 0,384 dB da configuração escolhida confirma o aviso metodológico de Le Roux et al. (2019) por outro caminho. Um único decibel, tirado de 24 estimativas, descreve mal uma ferramenta cujo erro está concentrado. O produtor que lesse só a média concluiria que o modelo não serve. O produtor que lê a tabela usa o kick e recusa as strings. As duas frases podem ser verdadeiras ao mesmo tempo, e só a segunda orienta a mixagem.</p>
<p>O trabalho não fecha a pergunta para todo modelo nem para todo gênero. Há um modelo, clipes curtos, uma voz que é sintética de propósito e um único trecho alinhado sem canto e sem master. A revisão continua sendo o eixo: a tarefa é estimação sob mistura processada, os conjuntos abertos têm viés, e o SDR médio de laboratório não é uma autorização de estúdio. A ilustração torna esse limite operável. Onde a sessão existe, a sessão continua melhor do que a estimativa. Onde a sessão não existe, a estimativa se justifica para bateria e baixo, e não se justifica para o resto do arranjo testado aqui.</p>
<p>O uso prático que decorre dessa delimitação cabe numa cadeia curta. Importa-se o stem de bateria estimado e confere-se o ataque contra a mistura, o que os onsets próximos de 1,000 autorizam a esperar. Importa-se o baixo só quando o grave da mistura não está ocupado por outro som sustentado; o clipe mascarado, com 0,843 dB, é o contraexemplo. Harmonia, cordas e voz sintética ficam de fora do bus, ou entram apenas como referência visual de espectrograma, não como áudio de arranjo. A cauda medida em 39,567 dB desaconselha usar o vocal estimado para recuperar ambiência. Essa cadeia é consequência dos quadros, não uma preferência de gênero.</p>
<p>Convém repetir o que o protocolo não mediu, para a conclusão não andar além da evidência. Não houve canto gravado, então a remoção de vocal de uma faixa de pop continua descrita pela literatura do desafio, não por estes −25,720 dB. Não houve master com compressão de barramento, então En Den Dino é um teto de soma limpa, não uma previsão para arquivo já limitado. Não houve segundo modelo. Spleeter e Open-Unmix permanecem como alternativas abertas citadas na revisão, à espera de protocolo igual se a pergunta passar a ser qual implementação muda o stem harmônico. Enquanto essa comparação não existe, a recomendação fica presa ao HT Demucs e aos materiais nomeados.</p>
"""
    return page("Artigo — Limites da separação automática de stems", body)


def report() -> str:
    body = """
<p class="center"><strong>RELATÓRIO DO PROTOCOLO COMPUTACIONAL</strong></p>
<p class="center">Limites da separação automática de stems como ferramenta de produção em música eletrônica</p>
<p class="center">Arthur Moura Barbosa</p>
<p class="center">Pós-graduação lato sensu em Produção Musical — Faculdade Central de Minas — 2026</p>
<h1>1 Objetivo do protocolo</h1>
<p>Este relatório registra a ilustração computacional que acompanha o artigo de revisão. O objetivo é medir, com stems conhecidos, em que etapa da produção eletrônica a estimativa do HT Demucs permanece utilizável. Não é uma pesquisa de campo e não há banca de escuta. Os limiares estão declarados abaixo.</p>
<h1>2 Material</h1>
<p>Seis clipes de 10 s, 44,1 kHz, 124 bpm, mistura igual à soma dos stems: remix denso, sample flip, rebalance de loop, vocal seco, vocal com reverberação e estresse de transiente, subgrave e fase. A voz é um tom com formantes, não um canto gravado. En Den Dino contribui com um trecho de 20 s a partir de 16,94 s, soma de kick, hat, snare, baixo e strings, sem vocal. A configuração aplicada a todos os quadros de stem é a vencedora da grade: dois deslocamentos temporais e sobreposição de 0,25.</p>
<h1>3 Critérios</h1>
<p>SI-SDR igual ou superior a 8 dB: utilizável com correção leve. De 4 dB até menos de 8 dB: utilizável com edição. Abaixo de 4 dB: quebra. A grade também observou erro médio abaixo de 80 Hz até 8 dB e correlação média de onset de pelo menos 0,35. Nenhuma configuração cumpriu o teto de subgrave. A escolhida foi a de maior SI-SDR médio, 0,384 dB. A média refeita nos arquivos de 16 bits é 0,386 dB.</p>
<h1>4 Grade</h1>
<p class="caption">Quadro 1 — Quatro configurações do HT Demucs</p>
<table>
<thead><tr><th>Deslocamentos</th><th>Sobreposição</th><th>SI-SDR médio</th><th>Erro de sub médio</th><th>Onset médio</th><th>Escolhida</th></tr></thead>
<tbody id="grade-body"></tbody>
</table>
<p>Fonte: protocolo computacional deste trabalho (2026).</p>
<p>Aumentar a sobreposição de 0,25 para 0,50 não melhorou a média. O segundo deslocamento melhorou a média em relação a um deslocamento só. A diferença entre a melhor configuração e a seguinte ficou acima de 0,3 dB, então o critério de ficar com a mais leve não se aplicou.</p>
<h1>5 Corpus controlado</h1>
<p>Bateria e baixo ficam acima de 14 dB em cinco dos seis clipes. A exceção é o baixo do rebalance, em 0,843 dB, quando uma síntese grave ocupa a mesma banda. A harmonia fica entre 3,243 dB e 3,620 dB no corpus e é classificada como quebra. A voz sintética fica entre −17,751 dB e −38,372 dB. No clipe reverberado, a energia dos outros stems na cauda supera a do vocal estimado em 39,567 dB. O clipe de estresse não derrubou o kit: a bateria permaneceu em 16,380 dB e o baixo em 40 Hz permaneceu em 16,817 dB.</p>
""" + "\n".join(
        table(f"tb-{clip['id']}", f"Quadro {index} — {clip['label']}")
        for index, clip in enumerate(DATA["clips"], start=2)
    ) + """
<h1>6 En Den Dino</h1>
<p>No trecho alinhado, a bateria chega a 27,018 dB e o baixo a 12,299 dB. As strings caem a −40,335 dB. Não havia vocal de referência, e o vocal estimado ficou 55,106 dB abaixo da mistura. A soma limpa, sem master, já basta para a harmonia quebrar. Bateria e baixo, nesse mesmo caso favorável, são utilizáveis com correção leve.</p>
""" + table("tb-dino", "Quadro 8 — En Den Dino") + """
<h1>7 Leitura operacional</h1>
<p>Usar a estimativa para bateria eletrônica definida e para baixo que não divide o grave. Não usar a estimativa como sessão quando o alvo é harmonia, cordas, voz sintética, cauda reverberada ou o desfazimento de um mascaramento grave. A média de 0,384 dB não orienta essa escolha. A tabela por stem orienta.</p>
<h1>8 Limites</h1>
<p>Um modelo, clipes de dez e vinte segundos, voz sintética e um único multitrack sem canto e sem processamento não linear de master. Spleeter e Open-Unmix permanecem na revisão do artigo e não foram executados neste protocolo. Os arquivos longos de En Den Dino e os mixes de outros artistas ficam fora do repositório.</p>
"""
    return page("Relatório — protocolo de separação de stems", body)


def main() -> None:
    (ROOT / "artigo.html").write_text(article(), encoding="utf-8")
    (ROOT / "resultados.html").write_text(report(), encoding="utf-8")
    print("html ok")


if __name__ == "__main__":
    main()
