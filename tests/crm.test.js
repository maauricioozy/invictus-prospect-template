// O que o CRM guarda no navegador: nada se perde, nada troca de dono.
// Uso, na raiz do projeto: node --test tests/crm.test.js tests/nuvem.test.js
'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const { abrir, armazenamento, copia, loja, navegador, sorteio, AGENCIA, ESTADO_141, LOJAS } = require('./crm_de_mentira.js');

const V1 = ESTADO_141.invictus_crm, daVersao1 = (mais = {}) => abrir({ leads: ESTADO_141.leads, v1: V1, ...mais });
const DEPOIS = '2026-12-24T08:00:00'; // a hora de uma busca mais nova que a do CRM de mentira
const renumerada = () => copia(ESTADO_141.leads).reverse().map((l, i) => ({ ...l, id: i + 1 }));
const abrirCopia = (crm, c) => crm.fazer(`juntarCopia(lerCopia(${JSON.stringify(JSON.stringify(c))}))`);
function confereV1(crm) { // cada conversa da versão 1 inteira, na empresa que a versão 1 mostrava
  for (const l of ESTADO_141.leads) {
    const era = V1.leads[l.id], [ficou, ...mais] = crm.daEmpresa(l.nome);
    assert.equal(mais.length, 0, `${l.nome} não pode aparecer duas vezes`);
    for (const campo of ['proximo_passo_em', 'proximo_passo_tipo', 'proximo_passo_nota', 'motivo_perda']) assert.equal(ficou[campo], era[campo] || '', `${campo} de ${l.nome}`);
    assert.deepEqual([ficou.status, ficou.followup_num, ficou.notes, ficou.activity, ficou.outreach_state], [era.status, era.followup_num || 0, era.notes, era.activity, era.outreach_state || {}], l.nome);
  }
}

/* ---------- Quem vem da versão 1 ---------- */
test('quem vem da versão 1 confere antes, e com um clique traz tudo', () => {
  const crm = daVersao1(), chave = crm.guarda.invictus_crm;
  assert.equal(crm.ver('v1PorConferir()'), true);
  assert.deepEqual(crm.emAndamento(), [], 'nada entra sozinho');
  assert.equal(crm.salvo(), null, 'abrir não grava nada');
  crm.trazerV1();
  confereV1(crm);
  assert.equal(crm.salvo().theme, 'dark');
  assert.equal(crm.guarda.invictus_crm, chave, 'o que a versão 1 gravou fica como estava');
  const depois = abrir({ leads: ESTADO_141.leads, guarda: crm.guarda });
  confereV1(depois);
  assert.deepEqual([depois.ver('v1PorConferir()'), depois.ver('daV1().length')], [false, 0], 'não pergunta de novo');
  crm.desfazer();
  assert.deepEqual(crm.emAndamento(), []);
  assert.deepEqual([crm.ver('v1PorConferir()'), crm.ver('daV1().length')], [false, 8], 'desfez: a janela não insiste, e o menu continua com elas');
});

test('se a lista mudou depois da versão 1, dá para ver, recusar e voltar atrás', () => {
  const crm = daVersao1({ leads: renumerada(), gerado: DEPOIS }), chave = crm.guarda.invictus_crm;
  assert.deepEqual([crm.emAndamento(), crm.ver('v1PorConferir()')], [[], true]);
  crm.fazer('decidirV1()');
  assert.deepEqual([crm.emAndamento(), crm.ver('v1PorConferir()'), crm.ver('daV1().length')], [[], false, 8]);
  crm.trazerV1(); // trouxe por engano, com os números trocados
  assert.equal(crm.emAndamento().length, 8);
  crm.desfazer();
  assert.deepEqual([crm.emAndamento(), crm.guarda.invictus_crm], [[], chave]);
});

test('abrir uma página vazia antes não gasta a pergunta nem esconde as conversas', () => {
  const vazia = daVersao1({ leads: [] });
  assert.equal(vazia.ver('v1PorConferir()'), false);
  vazia.fazer('gravar()');
  const crm = abrir({ leads: ESTADO_141.leads, guarda: vazia.guarda });
  assert.equal(crm.ver('v1PorConferir()'), true);
  crm.trazerV1();
  confereV1(crm);
});

test('conversa da versão 1 com número que não existe na lista aparece à parte, sem sumir', () => {
  const leads = ESTADO_141.leads.filter(l => l.id !== 3), crm = daVersao1({ leads });
  crm.trazerV1();
  const [sem] = crm.daEmpresa('Empresa 3 da lista anterior');
  assert.deepEqual([sem.antes, sem.status, sem.notes], [true, V1.leads[3].status, V1.leads[3].notes]);
  const depois = abrir({ leads, guarda: crm.guarda });
  assert.deepEqual([depois.daEmpresa('Empresa 3 da lista anterior').length, depois.ver('daV1().length')], [1, 0]);
});

test('o que for anotado depois na versão 1 pergunta de novo, só pelo que falta', () => {
  const crm = daVersao1();
  crm.trazerV1();
  crm.fazer("mover('1', 'ganhou')");
  const v1 = { ...copia(V1), theme: 'light' }; // a versão 1 regrava tudo quando a pessoa troca o tema
  crm.guarda.invictus_crm = JSON.stringify(v1);
  assert.equal(abrir({ leads: ESTADO_141.leads, guarda: crm.guarda }).ver('v1PorConferir()'), false, 'tema não é conversa');
  v1.leads[2].notes.unshift({ t: new Date('2026-12-23T18:00:00').getTime(), text: 'anotada na versão 1, depois' });
  crm.guarda.invictus_crm = JSON.stringify(v1);
  const depois = abrir({ leads: ESTADO_141.leads, guarda: crm.guarda, agora: '2026-12-23T19:00:00' });
  assert.deepEqual([depois.ver('v1PorConferir()'), depois.ver('daV1().map(x => x.l.id)')], [true, ['2']]);
  depois.trazerV1();
  assert.deepEqual([depois.notas(2), depois.r(1).status], [['anotada na versão 1, depois'], 'ganhou']);
});

test('depois de trazidas, as conversas seguem a empresa quando a busca recomeça os números', () => {
  const antes = daVersao1();
  antes.trazerV1();
  const crm = abrir({ leads: renumerada(), guarda: antes.guarda, gerado: DEPOIS });
  confereV1(crm);
  assert.equal(crm.ver('v1PorConferir()'), false);
  const v1 = copia(V1); // e a versão 1, aberta de novo, ainda anota pelo número antigo
  v1.leads[2].notes.unshift({ t: new Date('2026-12-24T09:00:00').getTime(), text: 'pelo número antigo' });
  crm.guarda.invictus_crm = JSON.stringify(v1);
  const outraVez = abrir({ leads: renumerada(), guarda: crm.guarda, gerado: DEPOIS, agora: '2026-12-24T10:00:00' });
  outraVez.trazerV1();
  confereV1(outraVez);
  assert.deepEqual(outraVez.daEmpresa('Empresa 2 da lista anterior').map(r => r.notes[0].text), ['pelo número antigo'], 'os números mudaram: fica à parte em vez de cair na empresa errada');
});

test('lê a chave das versões até a 1.3.2 e não mexe nela', () => {
  const antigo = JSON.stringify({ leads: { 1: { status: 'respondeu', notes: [], activity: [{ t: 1797855303004, type: 'status', msg: 'Movido para Respondeu' }] } }, theme: 'dark' });
  const crm = abrir({ leads: LOJAS, chaves: { exemplo_crm_bh_2026_04_22: antigo } });
  assert.equal(crm.ver('v1PorConferir()'), true);
  crm.trazerV1();
  assert.deepEqual([crm.r(1).status, crm.guarda.exemplo_crm_bh_2026_04_22], ['respondeu', antigo]);
});

/* ---------- Quem é quem ---------- */
test('a busca seguinte recomeça os números, e cada conversa continua na empresa certa', () => {
  const antes = abrir({ leads: LOJAS });
  antes.fazer("mover('1', 'respondeu'); mover('3', 'ganhou')");
  const crm = abrir({ leads: [{ ...LOJAS[2], id: 1 }, { ...LOJAS[1], id: 2 }, { ...LOJAS[0], id: 3 }], salvo: antes.salvo(), gerado: DEPOIS });
  assert.deepEqual([1, 2, 3].map(id => crm.r(id).status), ['ganhou', 'novo', 'respondeu']);
});

test('empresa que não veio na busca nova continua no CRM, com a conversa inteira', () => {
  const antes = abrir({ leads: LOJAS });
  antes.fazer("mover('2', 'respondeu')");
  const crm = abrir({ leads: [loja(1, 'Cafeteria Grãoluar')], salvo: antes.salvo(), gerado: DEPOIS }), [oficina] = crm.daEmpresa('Oficina Brumazul');
  assert.deepEqual([oficina.status, oficina.antes], ['respondeu', true]);
  assert.deepEqual(crm.daEmpresa('Padaria Trigalume'), [], 'quem não tinha conversa sai junto com a busca');
  crm.nota(oficina.id, 'nota de depois');
  const depois = abrir({ leads: LOJAS, salvo: crm.salvo() });
  assert.deepEqual(depois.daEmpresa('Oficina Brumazul').map(r => [r.id, r.status, r.antes, r.notes[0].text]), [['2', 'respondeu', false, 'nota de depois']], 'voltou na busca: é a mesma, sem cópia');
});

test('página gerada vazia não apaga o que já estava salvo', () => {
  const antes = abrir({ leads: LOJAS });
  antes.fazer("mover('1', 'ganhou')");
  const vazia = abrir({ salvo: antes.salvo() });
  vazia.fazer('gravar()');
  assert.equal(abrir({ leads: LOJAS, salvo: vazia.salvo() }).r(1).status, 'ganhou');
});

test('mesmo nome em endereços diferentes são duas empresas, e o mesmo CNPJ em dois pontos do Maps também', () => {
  const rede = [loja(1, 'Ótica Lumirante', { endereco_completo: 'Rua A, 1' }), loja(2, 'Ótica Lumirante', { endereco_completo: 'Rua B, 2' }),
    loja(3, 'Café Um', { cnpj: '9'.repeat(14), maps_url: 'https://maps.example/?cid=111', endereco_completo: '' }), loja(4, 'Café Dois', { cnpj: '9'.repeat(14), maps_url: 'https://maps.example/?cid=222', endereco_completo: '' })];
  const antes = abrir({ leads: rede });
  antes.fazer("mover('2', 'proposta'); mover('4', 'ganhou')");
  const crm = abrir({ leads: [rede[3], rede[1], rede[0], rede[2]].map((l, i) => ({ ...l, id: i + 1 })), salvo: antes.salvo(), gerado: DEPOIS });
  assert.deepEqual(crm.ver('EMPRESAS.map(l => [l.endereco_completo || l.nome, reg(l.id).status])'), [['Café Dois', 'ganhou'], ['Rua B, 2', 'proposta'], ['Rua A, 1', 'novo'], ['Café Um', 'novo']]);
});

test('só uma filial veio na busca nova: ela não herda a conversa da outra', () => {
  const filial = { endereco_completo: 'Rua A, 1', cnpj: '11111111000111', telefone: '(00) 91111-1111' }, ponto = cid => ({ maps_url: `https://maps.example/?cid=${cid}` });
  const casos = { endereço: [{}, { endereco_completo: 'Rua B, 2' }], CNPJ: [{}, { cnpj: '11111111000222', endereco_completo: '' }], telefone: [{}, { telefone: '(00) 92222-2222', cnpj: '', endereco_completo: '' }],
    cidade: [{}, { cidade: 'Porto Imaginário', endereco_completo: '' }], 'ponto no Maps': [ponto(111), ponto(222)] };
  for (const [em, [esta, aquela]] of Object.entries(casos)) {
    const antes = abrir({ leads: [loja(1, 'Ótica Lumirante', { ...filial, ...esta })] });
    antes.fazer("mover('1', 'ganhou')");
    const crm = abrir({ leads: [loja(1, 'Ótica Lumirante', { ...filial, ...aquela })], salvo: antes.salvo(), gerado: DEPOIS });
    assert.deepEqual(crm.daEmpresa('Ótica Lumirante').map(r => [r.antes, r.status]), [[false, 'novo'], [true, 'ganhou']], `diferença só em ${em}`);
  }
});

test('número repetido na lista não junta empresas nem troca o dono na abertura seguinte', () => {
  const leads = [loja(1, 'Padaria'), loja('1-3', 'Oficina'), loja(1, 'Livraria'), loja(1, 'Ótica')], antes = abrir({ leads });
  const ids = antes.ver('EMPRESAS.map(l => l.id)');
  assert.equal(new Set(ids).size, 4);
  ids.forEach((id, i) => antes.nota(id, leads[i].nome));
  const crm = abrir({ leads: [leads[3], leads[0], leads[2], leads[1]], salvo: antes.salvo(), gerado: DEPOIS });
  assert.deepEqual(crm.ver('EMPRESAS.map(l => [l.nome, reg(l.id).notes[0].text])'), ['Ótica', 'Padaria', 'Livraria', 'Oficina'].map(n => [n, n]));
});

test('duas empresas que não têm nada que as diferencie: na mesma lista, o número decide', () => {
  const leads = [1, 2, 3].map(id => loja(id, 'Bom Gosto', { endereco_completo: '', telefone: '' })), antes = abrir({ leads });
  antes.nota(2, 'só da segunda');
  const crm = abrir({ leads, guarda: antes.guarda });
  assert.deepEqual([1, 2, 3].map(id => crm.notas(id)), [[], ['só da segunda'], []]);
});

test('o telefone só decide quando não há dúvida', () => {
  const fone = { telefone: '(00) 98888-7777', endereco_completo: '' };
  const antes = abrir({ leads: [loja(1, 'Barbearia Navalhume', fone)] });
  antes.fazer("mover('1', 'respondeu')");
  assert.equal(abrir({ leads: [loja(5, 'Navalhume Barbeiros', fone)], salvo: antes.salvo() }).r(5).status, 'respondeu');
  const duas = abrir({ leads: [loja(5, 'Navalhume Barbeiros', fone), loja(6, 'Outra Loja', fone)], salvo: antes.salvo() });
  assert.deepEqual([duas.r(5).status, duas.r(6).status], ['novo', 'novo']);
  assert.equal(duas.daEmpresa('Barbearia Navalhume')[0].status, 'respondeu', 'na dúvida, a conversa fica na empresa antiga');
  const dono = { telefone: '(00) 97777-6666' }, padaria = abrir({ leads: [loja(1, 'Padaria Trigalume', dono)] });
  padaria.fazer("mover('1', 'ganhou')");
  assert.equal(abrir({ leads: [loja(8, 'Cafeteria Grãoluar', dono)], salvo: padaria.salvo() }).r(8).status, 'novo', 'outra loja do mesmo dono não herda a conversa');
});

/* ---------- Agências ---------- */
test('duas listas sem data: o mesmo número não junta empresas diferentes de mesmo nome', () => {
  const lista = (cnpj, telefone) => ({ leads: [loja(1, 'Ótica Norte', { endereco_completo: '', cnpj, telefone })], gerado: '' }), umas = lista('11222333000181', '(31) 3333-1111');
  const crm = abrir(umas), { guarda } = crm;
  crm.fazer("mover('1', 'ganhou')");
  assert.deepEqual(abrir({ ...lista('99888777000166', '(31) 3333-2222'), guarda }).daEmpresa('Ótica Norte').map(r => [r.antes, r.status]), [[false, 'novo'], [true, 'ganhou']]);
  assert.deepEqual(abrir({ ...umas, guarda }).daEmpresa('Ótica Norte').map(r => [r.antes, r.status]), [[false, 'ganhou']], 'a mesma lista, refeita, é a mesma');
});

test('o andamento de outra agência vem inteiro, até o que o estado de lá não contou', () => {
  const nav = navegador({ leads: LOJAS, agencia: 'Antiga' }), uma = nav.aba(), outra = nav.aba();
  uma.crm.nota(1, 'da que fechou');
  uma.crm.fazer("mover('3', 'proposta')");
  nav.fechar(uma);
  outra.crm.nota(1, 'da outra');
  nav.fechar(outra);
  assert.deepEqual(Object.values(JSON.parse(nav.guardado['invictus_crm:Antiga']).leads).map(r => r.notes.length), [1], 'o estado de lá só tem uma nota');
  const nova = abrir({ leads: LOJAS, guarda: nav.guardado });
  assert.equal(nova.ver('deOutraAgencia.registros.length'), 2);
  nova.fazer('outraAgencia(true, deOutraAgencia)');
  assert.deepEqual([nova.notas(1).sort(), nova.r(3).status], [['da outra', 'da que fechou'], 'proposta']);
});

test('cada agência tem o seu andamento, e a cópia de uma não leva nada da outra', () => {
  const guarda = armazenamento(), a = abrir({ leads: LOJAS, guarda, agencia: 'Agência A' });
  a.nota(1, 'segredo da A');
  const b = abrir({ leads: [loja(7, 'Cafeteria Grãoluar')], guarda, agencia: 'Agência B' });
  b.nota(7, 'nota da B');
  assert.doesNotMatch(JSON.stringify(b.ver('paraCopia()')) + guarda['invictus_crm:Agência B'], /segredo/);
  abrirCopia(b, b.ver('paraCopia()'));
  assert.deepEqual(abrir({ leads: LOJAS, guarda, agencia: 'Agência A' }).notas(1), ['segredo da A']);
});

test('a mesma agência com outro nome: pergunta, traz e dá para voltar atrás', () => {
  for (const nome of ['Agência Antiga', '']) {
    const antes = abrir({ leads: LOJAS, agencia: nome }), { guarda } = antes;
    antes.fazer("mover('1', 'ganhou')");
    const crm = abrir({ leads: LOJAS, guarda });
    assert.deepEqual([crm.r(1).status, crm.ver('[deOutraAgencia.nome, deOutraAgencia.quantas]')], ['novo', [nome, 1]]);
    crm.fazer('outraAgencia(true, { ...deOutraAgencia, registros: [] })');
    assert.deepEqual([crm.janelas.at(-1), crm.r(1).status], [['agencia', true], 'novo'], 'mudou enquanto a janela estava aberta: mostra de novo');
    crm.fazer('outraAgencia(true, deOutraAgencia)');
    assert.deepEqual([crm.r(1).status, crm.ver('deOutraAgencia')], ['ganhou', null]);
    crm.desfazer();
    assert.deepEqual([crm.r(1).status, crm.ver('deOutraAgencia.quantas')], ['novo', 1], 'desfez: a pergunta volta');
    crm.fazer('outraAgencia(false, deOutraAgencia)');
    const depois = abrir({ leads: LOJAS, guarda });
    assert.deepEqual([depois.ver('deOutraAgencia'), depois.r(1).status], [null, 'novo'], 'não é a mesma: não pergunta de novo');
    assert.equal(abrir({ leads: LOJAS, guarda, agencia: nome }).r(1).status, 'ganhou', 'e a outra continua com o que é dela');
  }
});

test('da versão 1 só vêm as conversas marcadas, e as outras ficam para conferir', () => {
  const crm = daVersao1(), pares = crm.ver('daV1().map(parV1)');
  crm.fazer(`decidirV1(${JSON.stringify([...pares.slice(1), '99|99'])})`);
  assert.deepEqual([crm.janelas.at(-1), crm.emAndamento()], [['v1', true], []], 'um par que não existe mais: nada entra, e a pessoa confere de novo');
  crm.fazer(`decidirV1(${JSON.stringify(pares.slice(2))})`);
  const deFora = crm.ver('daV1().map(x => x.l.nome)');
  assert.deepEqual([crm.emAndamento().length, deFora.length, crm.aviso()], [6, 2, '6 conversas trazidas. 2 ficaram para conferir.']);
  for (const nome of deFora) assert.deepEqual(crm.daEmpresa(nome).map(r => [r.status, r.notes.length]), [['novo', 0]], nome);
  const depois = abrir({ leads: ESTADO_141.leads, guarda: crm.guarda });
  assert.deepEqual([depois.ver('v1PorConferir()'), depois.ver('daV1().length')], [true, 2]);
  depois.trazerV1();
  confereV1(depois);
});

test('conversa da versão 1 que já foi trazida com outro nome de agência não pergunta duas vezes', async () => {
  const antes = daVersao1({ agencia: 'Agência Antiga' }), pergunta = () => { const crm = abrir({ leads: ESTADO_141.leads, guarda: antes.guarda }); return [crm.ver('v1PorConferir()'), crm.ver('deOutraAgencia?.nome')]; };
  antes.trazerV1();
  assert.deepEqual(pergunta(), [false, 'Agência Antiga']);
  await antes.fazer('zerarMesmo(8)');
  assert.deepEqual(pergunta(), [false, undefined], 'nem depois de zerar');
});

/* ---------- Cópia de segurança ---------- */
test('a cópia abre igual em outro navegador, inclusive quem não está na lista de lá', () => {
  const crm = daVersao1();
  crm.trazerV1();
  const outro = abrir({ leads: renumerada().slice(0, 5), gerado: DEPOIS });
  abrirCopia(outro, crm.ver('paraCopia()'));
  assert.equal(outro.emAndamento().length, 8);
  for (const l of ESTADO_141.leads.filter(l => crm.emAndamento().includes(l.nome))) assert.deepEqual(outro.estado(outro.daEmpresa(l.nome)[0].id), crm.estado(l.id), l.nome);
  outro.desfazer();
  assert.deepEqual([outro.emAndamento(), outro.ver('EMPRESAS.length')], [[], 5]);
});

test('abrir uma cópia não mexe em quem não está nela, soma as notas de quem está, e a etapa e a data voltam a ser as da cópia', async () => {
  const crm = abrir({ leads: LOJAS });
  crm.nota(1, 'da cópia');
  crm.fazer("mover('1', 'abordado')");
  const guardada = crm.ver('paraCopia()'), { proximo_passo_em } = crm.r(1);
  await crm.passar(60000);
  crm.nota(1, 'de depois');
  crm.fazer("mover('1', 'ganhou'); mover('2', 'ganhou')");
  abrirCopia(crm, guardada);
  assert.deepEqual([crm.r(1).status, crm.r(1).proximo_passo_em, crm.notas(1).sort(), crm.r(2).status], ['abordado', proximo_passo_em, ['da cópia', 'de depois'], 'ganhou']);
  assert.equal(crm.ver('emDuvida().length'), 0, 'quem abre a cópia já decidiu qual etapa vale');
  crm.desfazer();
  assert.deepEqual([crm.r(1).status, crm.r(1).proximo_passo_em, crm.r(2).status], ['ganhou', '', 'ganhou']);
});

test('abrir uma cópia traz os textos começados, sem passar por cima do que está sendo escrito', () => {
  const crm = abrir({ leads: LOJAS }), rascunhos = () => [1, 2].map(id => crm.r(id).rascunho);
  crm.fazer("rascunhar('1', 'nota-nova', 'começado antes'); rascunhar('2', 'tipo', 'Reunião'); guardarRascunho()");
  const guardada = crm.ver('paraCopia()');
  crm.fazer("rascunhar('1', 'nota-nova', 'escrito agora'); largarRascunho('2', 'tipo')");
  abrirCopia(crm, guardada);
  assert.deepEqual(rascunhos(), [{ 'nota-nova': 'escrito agora' }, { tipo: 'Reunião' }]);
  crm.fazer("rascunhar('1', 'nota-nova', 'escrito agora, e mais um pouco'); guardarRascunho()");
  crm.desfazer();
  assert.deepEqual(rascunhos(), [{ 'nota-nova': 'escrito agora, e mais um pouco' }, undefined], 'desfazer tira o que a cópia trouxe, e só isso');
});

test('arquivo que não é uma cópia deste CRM é recusado, e nada muda', () => {
  const crm = abrir({ leads: LOJAS });
  crm.fazer("mover('1', 'ganhou')");
  const boa = crm.ver('paraCopia()'), antes = JSON.stringify(crm.guarda), ler = texto => crm.ver(`lerCopia(${JSON.stringify(texto)})`);
  const ruins = { 'lista de empresas': { leads: LOJAS, gerado_em: DEPOIS }, 'estado da versão 1': V1, 'guardados que não é lista': { ...boa, guardados: { x: 1 } }, 'registro sem etapa': { ...boa, guardados: [{ quem: {}, notes: [], activity: [] }] },
    'registro sem dono': { ...boa, leads: { 1: { ...boa.leads[1], quem: undefined } } }, 'de outra versão': { ...boa, versao: '3.0.0' }, 'de outro programa': { ...boa, app: 'outro' }, 'lista solta': [1, 2], nada: null,
    'mensagem que não é texto': { ...boa, leads: { 1: { ...boa.leads[1], outreach_state: { direta: { text: 123, status: 'editado' } } } } }, 'nome que não é texto': { ...boa, leads: { 1: { ...boa.leads[1], quem: { nome: {} } } } },
    'nome da ficha que não é texto': { ...boa, leads: { 1: { ...boa.leads[1], nome: 123 } } }, 'nota em branco': { ...boa, leads: { 1: { ...boa.leads[1], notes: [{ t: 5, text: '', msg: 'combinado' }] } } } };
  for (const [qual, x] of Object.entries(ruins)) assert.equal(ler(JSON.stringify(x)), null, qual);
  assert.equal(ler('{"app": "crm'), null, 'arquivo cortado');
  assert.equal(ler(JSON.stringify(boa)).registros.length, 1);
  assert.equal(JSON.stringify(crm.guarda), antes);
});

test('empresas de mesmo nome em cidades diferentes não trocam de conversa pela cópia', () => {
  const bom = cidade => loja(1, 'Bom Gosto', { cidade, endereco_completo: '', telefone: '' }), a = abrir({ leads: [bom('Vila Inventada')] }), b = abrir({ leads: [bom('Porto Imaginário')] }), vazio = abrir({ leads: LOJAS });
  a.nota(1, 'da Vila'); b.nota(1, 'do Porto');
  for (const x of [a, b]) abrirCopia(vazio, x.ver('paraCopia()'));
  assert.deepEqual(vazio.ver('comAndamento().map(l => [l.cidade, reg(l.id).notes.map(n => n.text)])'), [['Vila Inventada', ['da Vila']], ['Porto Imaginário', ['do Porto']]]);
  const depois = abrir({ leads: [bom('Porto Imaginário')], salvo: vazio.salvo(), gerado: DEPOIS });
  assert.deepEqual(depois.ver('EMPRESAS.map(l => [l.cidade, !!l.antes, reg(l.id).notes[0].text])'), [['Porto Imaginário', false, 'do Porto'], ['Vila Inventada', true, 'da Vila']]);
});

/* ---------- Duas abas ---------- */
test('duas abas: a mudança de uma não apaga a da outra, mesmo que o aviso do navegador atrase', () => {
  const guarda = armazenamento(), uma = abrir({ leads: LOJAS, guarda }), outra = abrir({ leads: LOJAS, guarda });
  uma.fazer("mover('1', 'abordado')");
  outra.fazer("mover('2', 'ganhou')");
  uma.nota(2, 'da primeira aba');
  outra.fazer("mover('3', 'respondeu')");
  const depois = abrir({ leads: LOJAS, guarda });
  assert.deepEqual([[1, 2, 3].map(id => depois.r(id).status), depois.notas(2)], [['abordado', 'ganhou', 'respondeu'], ['da primeira aba']]);
  outra.nota(1, 'e a aba foi fechada logo depois');
  uma.fazer("mudar('3', r => { r.status = 'ganhou'; })"); // ninguém mais vai juntar nada pela outra: toda mudança relê antes
  assert.deepEqual(abrir({ leads: LOJAS, guarda }).notas(1), ['e a aba foi fechada logo depois']);
});

test('duas abas gravando no mesmo instante: a que foi atropelada percebe e junta as duas', () => {
  const nav = navegador({ leads: LOJAS }), uma = nav.aba(), outra = nav.aba();
  uma.crm.nota(1, 'da primeira aba');
  outra.crm.fazer("rascunhar('1', 'nota-nova', 'texto começado'); guardarRascunho(); mover('2', 'ganhou')");
  nav.sair(uma);
  while (nav.sair(outra)); // a segunda gravou por cima sem saber da nota
  assert.doesNotMatch(nav.guardado[`invictus_crm:${AGENCIA}`], /da primeira aba/, 'é este o perigo');
  nav.assentar();
  for (const { crm } of nav.abas) assert.deepEqual([crm.notas(1), crm.r(1).rascunho, crm.r(2).status], [['da primeira aba'], { 'nota-nova': 'texto começado' }, 'ganhou']);
  const depois = nav.aba().crm;
  assert.deepEqual([depois.notas(1), depois.r(2).status], [['da primeira aba'], 'ganhou'], 'e é isso que fica guardado');
});

test('texto começado numa aba e nota salva na outra, no mesmo instante: os dois ficam', () => {
  const nav = navegador({ leads: LOJAS }), uma = nav.aba(), outra = nav.aba();
  uma.crm.nota(1, 'da primeira aba');
  outra.crm.fazer("rascunhar('1', 'nota-nova', 'texto começado'); guardarRascunho()");
  nav.assentar();
  for (const { crm } of nav.abas) assert.deepEqual([crm.notas(1), crm.r(1).rascunho], [['da primeira aba'], { 'nota-nova': 'texto começado' }]);
});

test('aba atropelada não traz de volta o que ela já tinha tirado', () => {
  const nav = navegador({ leads: LOJAS }), uma = nav.aba(), outra = nav.aba();
  uma.crm.fazer("rascunhar('1', 'nota-nova', 'ligar para a dona'); guardarRascunho()");
  uma.crm.nota(2, 'nota errada');
  nav.assentar(); // até aqui as duas sabem o mesmo
  uma.crm.desfazer();
  uma.crm.fazer("mudar('1', r => { r.notes.unshift({ t: Date.now(), text: 'ligar para a dona' }); esquecerRascunho(r, 'nota-nova'); })");
  outra.crm.fazer("mover('3', 'respondeu')");
  nav.sair(uma); nav.sair(uma); nav.sair(outra);
  nav.assentar();
  for (const { crm } of nav.abas) assert.deepEqual([crm.notas(1), crm.r(1).rascunho, crm.notas(2), crm.r(3).status], [['ligar para a dona'], undefined, [], 'respondeu']);
});

test('zerar numa aba enquanto a outra grava: zera assim mesmo, e só o que é novo fica', async () => {
  const nav = navegador({ leads: LOJAS }), uma = nav.aba(), outra = nav.aba();
  for (const id of [1, 2, 3]) uma.crm.nota(id, `antiga ${id}`);
  uma.crm.fazer("incluirAntiga({ nome: 'Loja de outra busca', cidade: 'Vila Inventada' }, registro({ status: 'ganhou' })); gravar()");
  nav.assentar();
  await uma.crm.fazer('zerarMesmo(4)');
  outra.crm.nota(2, 'nova');
  while (nav.sair(uma));
  nav.assentar();
  for (const { crm } of nav.abas) assert.deepEqual([crm.emAndamento(), crm.notas(2), crm.ver('EMPRESAS.length'), crm.ver('estado.zerado')], [['Oficina Brumazul'], ['nova'], 3, '2026-12-23T08:00:00']);
});

test('aba esquecida aberta há dias: o que a outra desfez não volta', async () => {
  const nav = navegador({ leads: LOJAS }), esquecida = nav.aba(), outra = nav.aba();
  esquecida.crm.nota(1, 'de dois dias atrás');
  nav.assentar();
  for (const { crm } of nav.abas) await crm.passar(2 * 864e5);
  outra.crm.fazer("mudar('1', r => { r.notes = []; })");
  nav.assentar();
  esquecida.crm.nota(2, 'depois');
  nav.assentar();
  for (const { crm } of [...nav.abas, nav.aba()]) assert.deepEqual([crm.notas(1), crm.notas(2)], [[], ['depois']]);
});

test('a aba que gravou fecha antes de a outra saber: nada do que ela fez se perde', async () => {
  for (const salto of [0, 2 * 864e5, -2 * 864e5]) { // o relógio do computador certo, adiantado dois dias ou atrasado dois dias no meio
    const nav = navegador({ leads: LOJAS }), autora = nav.aba(), outra = nav.aba();
    autora.crm.nota(1, 'da que fechou');
    autora.crm.fazer("mover('2', 'ganhou')");
    autora.crm.fazer("rascunhar('3', 'nota-nova', 'texto começado'); guardarRascunho()");
    outra.crm.acertarRelogio(salto);
    outra.crm.nota(1, 'da que ficou'); // ainda sem saber da primeira, grava o estado inteiro por cima
    nav.fechar(autora);
    nav.assentar();
    outra.crm.nota(1, 'mais uma');
    nav.fechar(outra);
    const { crm } = nav.aba();
    assert.deepEqual([crm.notas(1).sort(), crm.r(2).status, crm.r(3).rascunho], [['da que fechou', 'da que ficou', 'mais uma'], 'ganhou', { 'nota-nova': 'texto começado' }], `salto de ${salto}`);
  }
});

test('a aba que fechou tinha outra lista: a nota dela fica na empresa certa, até quando a lista nova não tem essa empresa', () => {
  for (const leads of [copia(LOJAS).reverse().map((l, i) => ({ ...l, id: i + 1 })), LOJAS.slice(1)]) {
    const nav = navegador({ leads: LOJAS }), autora = nav.aba(), outra = nav.aba({ leads, gerado: DEPOIS });
    autora.crm.nota(1, 'da que fechou');
    outra.crm.nota(leads[0].id, 'da que ficou'); // grava por cima, ainda sem saber da primeira
    nav.fechar(autora);
    nav.assentar();
    for (const { crm } of [outra, nav.aba({ leads, gerado: DEPOIS })]) {
      const notas = nome => crm.daEmpresa(nome).map(r => r.notes.map(n => n.text));
      assert.deepEqual([notas(LOJAS[0].nome), notas(leads[0].nome)], [[['da que fechou']], [['da que ficou']]]);
    }
  }
});

test('antes de mudar, a aba relê: o que a outra fez horas atrás continua lá', async () => {
  const ativa = abrir({ leads: LOJAS }), parada = abrir({ leads: LOJAS, guarda: ativa.guarda });
  for (let n = 1; n <= 150; n++) { ativa.nota(1, `nota ${n}`); await ativa.passar(60000); }
  assert.deepEqual([ativa.lances().length, ativa.salvo().contados.length], [101, 101], 'os mais antigos já saíram');
  parada.nota(2, 'da parada');
  const crm = abrir({ leads: LOJAS, guarda: ativa.guarda });
  assert.deepEqual([crm.notas(1).length, crm.notas(2)], [150, ['da parada']]);
});

test('vendida numa aba e adiada na outra: fica vendida, e sai da fila de ligações', () => {
  for (const primeiro of [0, 1]) {
    const nav = navegador({ leads: LOJAS }), uma = nav.aba(), outra = nav.aba(), vende = () => uma.crm.fazer("mover('2', 'ganhou')"), adia = () => outra.crm.fazer("adiar('2', 3)");
    uma.crm.fazer("mover('2', 'abordado')");
    nav.assentar();
    for (const acao of primeiro ? [adia, vende] : [vende, adia]) acao();
    nav.assentar();
    for (const { crm } of nav.abas) assert.deepEqual([crm.r(2).status, crm.r(2).proximo_passo_em, crm.ver('emDuvida().length')], ['ganhou', '', 0]);
  }
});

test('mover a empresa que estava em dúvida também responde qual etapa vale', () => {
  const nav = navegador({ leads: LOJAS }), uma = nav.aba(), outra = nav.aba(), duvidas = () => nav.abas.map(({ crm }) => [crm.r(2).status, crm.ver('emDuvida().length')]);
  uma.crm.fazer("mover('2', 'ganhou')");
  outra.crm.fazer("mover('2', 'proposta')");
  nav.assentar();
  assert.deepEqual(duvidas(), Array(2).fill(['ganhou', 1]));
  outra.crm.fazer("mover('2', 'respondeu')");
  nav.assentar();
  assert.deepEqual(duvidas(), Array(2).fill(['respondeu', 0]));
});

test('duas respostas diferentes ao mesmo tempo: a dúvida continua, em vez de uma valer calada', () => {
  const nav = navegador({ leads: LOJAS }), uma = nav.aba(), outra = nav.aba(), duvidas = () => nav.abas.map(({ crm }) => [crm.r(2).status, crm.ver('emDuvida().length')]);
  uma.crm.fazer("mover('2', 'ganhou')");
  outra.crm.fazer("mover('2', 'proposta')");
  nav.assentar();
  uma.crm.fazer("conferirEtapa('2', false, duvidaDe('2'))"); // é a que ficou
  outra.crm.fazer("conferirEtapa('2', true, duvidaDe('2'))"); // é a outra
  assert.deepEqual(duvidas(), [['ganhou', 0], ['proposta', 0]]);
  nav.assentar();
  assert.deepEqual(duvidas(), Array(2).fill(['ganhou', 1]));
});

test('uma aba parada enquanto a outra faz centenas de mudanças não apaga nenhuma', async () => {
  const nav = navegador({ leads: LOJAS }), ativa = nav.aba(), parada = nav.aba();
  for (let n = 1; n <= 250; n++) { ativa.crm.nota(1, `nota ${n}`); await ativa.crm.passar(1000); }
  parada.crm.nota(1, 'da parada');
  nav.fechar(ativa);
  nav.assentar();
  const { crm } = nav.aba();
  assert.equal(new Set(crm.notas(1)).size, 251);
  for (const uma of [crm, parada.crm]) await uma.passar(2 * 36e5);
  assert.equal(crm.lances().length, 251);
  for (const texto of ['horas depois', 'e mais uma']) crm.nota(2, texto);
  assert.deepEqual([crm.lances().length, abrir({ leads: LOJAS, guarda: crm.guarda }).notas(1).length], [101, 251], 'passada uma hora, ficam só os últimos');
});

const ANOS = 5 * 365 * 24 * 36e5;
test('o relógio do computador foi atrasado: a mensagem escrita por último continua sendo a que vale', () => {
  for (const aprovou of [false, true]) {
    const nav = navegador({ leads: [{ ...LOJAS[0], outreach_drafts: [{ variant: 'direta', message: 'a da IA', valid: true }] }, LOJAS[1]] }), uma = nav.aba(), outra = nav.aba();
    uma.crm.fazer("escreverMensagem('1', 'direta', 'a antiga')");
    outra.crm.nota(2, 'ainda sem saber da mensagem');
    outra.crm.acertarRelogio(-36e5);
    outra.crm.fazer(aprovou ? "aprovarMensagem('1', 'direta')" : "escreverMensagem('1', 'direta', 'a nova')");
    nav.assentar();
    for (const { crm } of [...nav.abas, nav.aba()]) {
      const { status, text, antes } = crm.r(1).outreach_state.direta;
      assert.deepEqual([status, text === 'a antiga', antes], [aprovou ? 'aprovado' : 'editado', false, 'a antiga']);
    }
  }
});

test('o relógio esteve anos no futuro e voltou: as mudanças guardadas não se acumulam para sempre', async () => {
  const { crm } = navegador({ leads: LOJAS }).aba();
  crm.acertarRelogio(ANOS);
  crm.nota(1, 'com o relógio errado');
  crm.acertarRelogio(-ANOS);
  for (let n = 1; n <= 300; n++) crm.nota(1, `nota ${n}`);
  assert.equal(crm.lances().length, 301, 'são todas de agora: outra aba pode não ter visto nenhuma');
  await crm.passar(36e5);
  crm.nota(1, 'uma hora depois');
  assert.deepEqual([crm.lances().length, abrir({ leads: LOJAS, guarda: crm.guarda }).notas(1).length], [101, 302]);
});

test('acertar o relógio do computador não apaga o que a outra aba ainda não viu', () => {
  for (const [antes, noMeio] of [[0, 0], [ANOS, 0], [0, 2 * 36e5], [-ANOS, ANOS], [ANOS, -ANOS]]) {
    const nav = navegador({ leads: LOJAS }), autora = nav.aba(), parada = nav.aba();
    autora.crm.acertarRelogio(antes);
    autora.crm.nota(1, 'nota 0');
    autora.crm.acertarRelogio(-antes);
    for (let n = 1; n <= 120; n++) { if (n === 110) autora.crm.acertarRelogio(noMeio); autora.crm.nota(1, `nota ${n}`); }
    nav.fechar(autora);
    parada.crm.nota(2, 'da parada'); // sem ter recebido nenhum recado
    nav.fechar(parada);
    const { crm } = nav.aba();
    assert.deepEqual([new Set(crm.notas(1)).size, crm.notas(2)], [121, ['da parada']], `${antes} e ${noMeio}`);
  }
});

test('quem abre o CRM no dia seguinte tira do navegador as mudanças antigas, na primeira que fizer', () => {
  const crm = abrir({ leads: LOJAS });
  for (let n = 1; n <= 150; n++) crm.nota(1, `nota ${n}`);
  const depois = abrir({ leads: LOJAS, guarda: crm.guarda, agora: '2026-12-24T10:00:00' });
  depois.nota(2, 'outro dia');
  assert.deepEqual([depois.lances().length, depois.notas(1).length], [101, 150]);
});

test('uma mudança que não abre não conta como vista, e as outras valem: se ela voltar inteira, entra', () => {
  const uma = abrir({ leads: LOJAS }), { guarda } = uma, de = () => abrir({ leads: LOJAS, guarda });
  for (const texto of ['a', 'b', 'c']) uma.nota(1, texto);
  const [, segunda] = uma.lances(), inteira = guarda[segunda];
  delete guarda[`invictus_crm:${AGENCIA}`];
  guarda[segunda] = inteira.slice(0, 40);
  const outra = de();
  assert.deepEqual(outra.notas(1), ['c', 'a']);
  outra.nota(1, 'd');
  guarda[segunda] = inteira;
  assert.deepEqual(de().notas(1).sort(), ['a', 'b', 'c', 'd']);
});

test('três etapas diferentes para a mesma empresa: a pergunta é entre as duas mais fortes, em qualquer ordem de chegada', () => {
  const crm = abrir({ leads: LOJAS }), em = etapa => { crm.fazer(`mover('1', '${etapa}')`); const r = crm.estado(1); crm.desfazer(); return r; };
  const base = crm.estado(1), tres = ['ganhou', 'agendado', 'proposta'].map(em), junta = (a, b) => crm.ver(`tresLados(${JSON.stringify(a)}, ${JSON.stringify(b)}, ${JSON.stringify(base)})`);
  for (const [a, b, c] of [[0, 1, 2], [0, 2, 1], [1, 2, 0], [1, 0, 2], [2, 0, 1], [2, 1, 0]].map(ordem => ordem.map(i => tres[i]))) {
    for (const r of [junta(junta(a, b), c), junta(a, junta(b, c))]) {
      const duvidas = r.activity.filter(x => x.type === 'conflito');
      assert.deepEqual([r.status, duvidas.map(x => x.outra.status)], ['ganhou', ['proposta']]);
    }
  }
});

test('ir e voltar também é decisão: vale a última mudança de etapa', async () => {
  const nav = navegador({ leads: LOJAS }), uma = nav.aba(), outra = nav.aba();
  uma.crm.fazer("mover('2', 'ganhou')");
  nav.assentar(); // as duas sabem que ela ganhou
  for (const [aba, etapa] of [[uma, 'abordado'], [outra, 'respondeu'], [uma, 'ganhou']]) {
    for (const { crm } of nav.abas) await crm.passar(1000);
    aba.crm.fazer(`mover('2', '${etapa}')`);
  }
  nav.assentar();
  for (const { crm } of nav.abas) assert.equal(crm.r(2).status, 'ganhou');
});

test('sem espaço para gravar, e outra aba grava no meio: quando couber, as duas coisas ficam', () => {
  const nav = navegador({ leads: LOJAS }), uma = nav.aba(), outra = nav.aba();
  uma.guarda.limite = 10;
  uma.crm.nota(1, 'não coube');
  assert.equal(uma.crm.ver('semGravar'), true);
  outra.crm.nota(2, 'da outra aba');
  nav.assentar();
  assert.deepEqual([uma.crm.notas(1), uma.crm.notas(2)], [['não coube'], ['da outra aba']]);
  uma.guarda.limite = Infinity;
  uma.crm.fazer("mover('3', 'ganhou')");
  nav.assentar();
  for (const crm of [...nav.abas, nav.aba()].map(a => a.crm)) assert.deepEqual([crm.notas(1), crm.notas(2), crm.r(3).status], [['não coube'], ['da outra aba'], 'ganhou']);
});

test('com o espaço no fim, a mudança não fica só no estado, que outra aba ainda pode regravar', () => {
  const antiga = loja(9, 'Sapataria Velha', { proposta_valor: 'y'.repeat(900) }), leads = LOJAS.map(l => ({ ...l, proposta_valor: 'x'.repeat(900) })), antes = abrir({ leads: [antiga] });
  antes.nota(9, 'da lista passada');
  const nav = navegador({ leads });
  Object.assign(nav.guardado, antes.guarda);
  const uma = nav.aba(), outra = nav.aba();
  uma.crm.nota(1, 'primeira');
  nav.assentar();
  assert.equal(uma.crm.ver('apertado'), false);
  uma.guarda.limite = uma.guarda.ocupado() + 150; // cabe a nota no estado, mas não cabe mais um lance
  uma.crm.nota(1, 'segunda');
  assert.deepEqual([uma.crm.ver('esperando.size'), uma.crm.ver('semGravar'), uma.crm.ver('apertado')], [0, false, true], 'abriu espaço para o lance e avisou');
  nav.fechar(uma);
  outra.crm.nota(2, 'da outra aba'); // ainda não tinha visto a segunda
  nav.assentar();
  const { crm, guarda } = nav.aba();
  assert.deepEqual([crm.notas(1), crm.notas(2)], [['segunda', 'primeira'], ['da outra aba']]);
  guarda.limite = guarda.ocupado() + 60;
  crm.nota(1, 'x'.repeat(800)); // cabe no estado, sem os dados de quem está na lista, e o lance não cabe nem assim
  assert.deepEqual([crm.ver('esperando.size'), crm.ver('semGravar'), crm.ver('apertado')], [1, false, true]);
  const depois = abrir({ leads, guarda });
  assert.deepEqual([depois.notas(1).length, depois.ver(`empresa(EMPRESAS.find(l => l.nome === 'Sapataria Velha').id).proposta_valor.length`)], [3, 900], 'quem saiu da lista não perde os dados por causa do lance');
  guarda.limite = Infinity;
  crm.nota(1, 'folgou');
  assert.deepEqual([crm.ver('esperando.size'), crm.ver('apertado')], [0, false]);
});

test('a mesma etapa com outro dia de retorno também é outra dúvida', () => {
  for (const troca of ["r.proximo_passo_em = '2027-01-08'", "conflito(r).outra = { ...conflito(r).outra, proximo_passo_em: '2027-01-08' }"]) {
    const nav = navegador({ leads: LOJAS }), { crm } = nav.aba(), outra = nav.aba();
    crm.fazer("mover('2', 'agendado')");
    outra.crm.fazer("mover('2', 'proposta')");
    nav.assentar();
    const vista = crm.ver("duvidaDe('2')");
    crm.fazer(`mexer('2', r => { ${troca}; })`);
    assert.deepEqual([crm.fazer(`conferirEtapa('2', true, '${vista}')`), crm.ver('emDuvida().length')], [false, 1], troca);
  }
});

test('o que se confirma é o que estava na janela: se mudou por baixo, ela pergunta de novo', () => {
  const nav = navegador({ leads: LOJAS }), uma = nav.aba(), outra = nav.aba();
  uma.crm.fazer("mover('2', 'ganhou')");
  outra.crm.fazer("mover('2', 'proposta')");
  nav.assentar();
  const { crm } = uma, vista = crm.ver("duvidaDe('2')"), agora = () => [crm.r(2).status, crm.ver("conflito(reg('2'))?.outra.status")];
  crm.fazer("mexer('2', r => { conflito(r).outra = { ...conflito(r).outra, status: 'agendado' }; })");
  assert.deepEqual([crm.fazer(`conferirEtapa('2', true, '${vista}')`), agora()], [false, ['ganhou', 'agendado']], 'a pessoa viu Proposta, e não Agendado');
  assert.deepEqual([crm.fazer("conferirEtapa('2', true, duvidaDe('2'))"), agora()], [true, ['agendado', undefined]]);
  assert.deepEqual([crm.fazer(`conferirEtapa('2', false, '${vista}')`), agora(), crm.aviso()], [false, ['agendado', undefined], 'Já estava conferido: Oficina Brumazul em Agendado.']);
});

test('duas agências por conferir: a resposta vale para a que estava na janela', () => {
  const { guarda } = abrir({ leads: LOJAS, agencia: 'Agência Um' });
  for (const agencia of ['Agência Um', 'Agência Dois']) abrir({ leads: LOJAS, guarda, agencia }).nota(1, `nota da ${agencia}`);
  const crm = abrir({ leads: LOJAS, guarda }), vista = crm.ver('deOutraAgencia'), outra = abrir({ leads: LOJAS, guarda });
  outra.fazer('outraAgencia(false, deOutraAgencia)'); // respondida em outra aba: agora a pergunta é sobre a segunda
  for (const sim of [true, false]) {
    crm.fazer(`outraAgencia(${sim}, ${JSON.stringify(vista)})`);
    assert.deepEqual([crm.janelas.at(-1), crm.notas(1), crm.ver('estado.separadas'), crm.ver('deOutraAgencia.nome') === vista.nome], [['agencia', true], [], [vista.nome], false]);
  }
  abrir({ leads: LOJAS, guarda, agencia: crm.ver('deOutraAgencia.nome') }).nota(1, 'mais uma');
  const quieta = crm.ver('deOutraAgencia');
  crm.fazer(`outraAgencia(true, ${JSON.stringify(quieta)})`);
  assert.deepEqual([crm.janelas.at(-1), crm.notas(1)], [['agencia', true], []], 'a mesma agência, com uma nota que a pessoa não viu');
  crm.fazer(`outraAgencia(false, ${JSON.stringify(quieta)})`);
  assert.equal(crm.ver('estado.separadas.length'), 2, 'para o Não, basta ser a mesma agência');
});

test('desfazer o zerar com outro texto já começado: a cópia guardada só sai quando tudo voltou', async () => {
  for (const novo of [false, true]) {
    const crm = abrir({ leads: LOJAS });
    crm.nota(1, 'combinado');
    crm.fazer("rascunhar('1', 'nota-nova', 'texto antigo'); rascunhar('1', 'tipo', 'Ligar'); guardarRascunho()");
    await crm.fazer('zerarMesmo(1)');
    if (novo) crm.fazer("rascunhar('1', 'nota-nova', 'texto novo'); guardarRascunho()");
    crm.desfazer();
    assert.deepEqual([crm.notas(1), crm.r(1).rascunho, crm.ver('zerados().length')], [['combinado'], { tipo: 'Ligar', 'nota-nova': novo ? 'texto novo' : 'texto antigo' }, novo ? 1 : 0]);
    assert.deepEqual(abrir({ leads: LOJAS, guarda: crm.guarda }).r(1).rascunho, crm.r(1).rascunho);
  }
});

/* O navegador entrega os recados quando quer, abas fecham no meio e o relógio do computador pula. Nada disso pode perder uma
   nota, trazer de volta a que foi desfeita, nem tirar uma venda sem que tenha mudado a etapa quem sabia dela. Em metade das
   vezes a aba fecha sem espaço para terminar de guardar: aí vale tudo o que a tela disse que estava salvo. */
for (const quantas of [2, 3]) test(`${quantas} abas gravando à vontade, fechando, sem espaço e com o relógio pulando: no fim todas têm tudo`, async () => {
  for (let semente = 1; semente <= 120; semente++) {
    const nav = navegador({ leads: LOJAS }), sorte = sorteio(semente), notas = new Set(), escolhida = {}, vendida = {}, folga = semente % 2, porUmFio = new Set();
    for (let i = 0; i < quantas; i++) nav.aba();
    for (let i = 0; i < 70; i++) {
      const a = nav.abas[sorte(quantas)], id = 1 + sorte(3), texto = `nota ${i}`, [ultima] = a.crm.notas(id), era = a.crm.r(id).status, emDuvida = () => a.crm.ver(`!!conflito(reg('${id}'))`), perguntou = emDuvida(), vez = sorte(13);
      for (const { crm } of nav.abas) await crm.passar(100); // o mesmo relógio para todas, e os textos começados se guardam sozinhos
      if (vez < 2) { a.crm.nota(id, texto); notas.add(texto); if (!folga && a.crm.aviso() !== 'Nota salva.') porUmFio.add(texto); }
      if (vez === 12) a.guarda.limite = a.guarda.limite === Infinity ? a.guarda.ocupado() : Infinity;
      if (vez === 2) a.crm.fazer(sorte(3) ? `mover('${id}', '${['abordado', 'respondeu', 'ganhou'][sorte(3)]}')` : `conferirEtapa('${id}', ${!!sorte(2)}, duvidaDe('${id}'))`);
      if (vez === 3) a.crm.fazer(`rascunhar('${id}', 'nota-nova', '${texto}')`);
      if (vez > 3 && vez < 9) nav[vez > 6 ? 'chegar' : 'sair'](a);
      if (vez === 9 && ultima) { a.crm.fazer(`mudar('${id}', r => { r.notes = r.notes.filter(n => n.text !== '${ultima}'); })`); if (!a.crm.notas(id).includes(ultima)) notas.delete(ultima); if (!folga && a.crm.ver('esperando.size')) porUmFio.add(ultima); }
      if (vez === 2 && !folga && a.crm.ver('esperando.size')) porUmFio.add(String(id));
      if (vez === 10 && !sorte(3)) { if (folga) a.guarda.limite = Infinity; a.crm.fazer('guardarRascunho()'); nav.fechar(a); nav.aba(); }
      if (vez === 11 && !sorte(3)) { const salto = (sorte(5) - 2) * 864e5; for (const { crm } of nav.abas) crm.acertarRelogio(salto); }
      const ficou = nav.abas.includes(a) ? a.crm.r(id).status : era;
      if (vez === 2 && (ficou !== era || perguntou && !emDuvida())) { escolhida[id] = ficou; vendida[id] = ficou === 'ganhou' || vendida[id] && era !== 'ganhou'; }
    }
    for (const { guarda, crm } of nav.abas) { guarda.limite = Infinity; await crm.passar(700); crm.fazer('guardarRascunho()'); }
    nav.assentar();
    const todas = [...nav.abas, nav.aba()].map(a => a.crm), [primeira, ...demais] = todas.map(crm => crm.ver('paraGravar().leads')), tem = new Set(Object.values(primeira).flatMap(r => r.notes.map(n => n.text)));
    for (const outra of demais) assert.deepEqual(outra, primeira, `semente ${semente}: as abas ficaram diferentes`);
    assert.deepEqual([...notas].filter(n => !tem.has(n) && !porUmFio.has(n)), [], `semente ${semente}: sumiu nota`);
    assert.deepEqual([...tem].filter(n => !notas.has(n) && !porUmFio.has(n)), [], `semente ${semente}: voltou nota que tinha sido desfeita`);
    for (const id of Object.keys(escolhida).filter(id => !porUmFio.has(id))) {
      const { status } = todas[0].r(id);
      if (vendida[id]) assert.equal(status, 'ganhou', `semente ${semente}: sumiu a venda da empresa ${id}`);
      assert.ok(status === escolhida[id] || todas[0].ver(`!!conflito(reg('${id}'))`), `semente ${semente}: ficou ${status}, a última escolha foi ${escolhida[id]}, e ninguém perguntou`);
    }
  }
});

test('o recado da outra aba não troca o texto que está sendo escrito agora, nem no primeiro uso', () => {
  for (const jaUsou of [false, true]) {
    const nav = navegador({ leads: LOJAS }), uma = nav.aba(), outra = nav.aba();
    if (jaUsou) { uma.crm.nota(1, 'antes'); nav.assentar(); }
    uma.crm.fazer("rascunhar('3', 'nota-nova', 'escrito aqui')");
    outra.crm.fazer("rascunhar('3', 'nota-nova', 'escrito na outra'); guardarRascunho()");
    while (nav.sair(outra) || nav.chegar(uma)) assert.equal(uma.crm.r(3).rascunho['nota-nova'], 'escrito aqui');
    uma.crm.fazer('guardarRascunho()');
    nav.assentar();
    for (const { crm } of [...nav.abas, nav.aba()]) assert.deepEqual(crm.r(3).rascunho, { 'nota-nova': 'escrito aqui' });
  }
});

test('texto que está sendo escrito não some quando outra aba grava, nem volta depois de salvo', async () => {
  const guarda = armazenamento(), uma = abrir({ leads: LOJAS, guarda }), outra = abrir({ leads: LOJAS, guarda });
  uma.fazer("rascunhar('1', 'nota-nova', 'ligar para a do')");
  outra.fazer("mover('1', 'abordado')");
  uma.fazer('atualizar()'); // o que a página faz quando o navegador avisa que outra aba gravou
  assert.deepEqual([uma.r(1).rascunho, uma.r(1).status], [{ 'nota-nova': 'ligar para a do' }, 'abordado']);
  await uma.passar(700);
  assert.deepEqual(abrir({ leads: LOJAS, guarda }).r(1).rascunho, { 'nota-nova': 'ligar para a do' });
  uma.fazer("mudar('1', r => { r.notes.unshift({ t: Date.now(), text: 'ligar para a dona' }); esquecerRascunho(r, 'nota-nova'); })");
  outra.fazer("mover('1', 'respondeu')");
  const depois = abrir({ leads: LOJAS, guarda });
  assert.deepEqual([depois.r(1).rascunho, depois.notas(1), depois.r(1).status], [undefined, ['ligar para a dona'], 'respondeu']);
  uma.fazer("rascunhar('3', 'nota-nova', 'só comecei')"); // empresa sem conversa nenhuma, só com o texto começado
  await uma.passar(700);
  assert.deepEqual(abrir({ leads: LOJAS, guarda }).r(3).rascunho, { 'nota-nova': 'só comecei' });
});

test('desfazer não passa por cima do que mudou depois em outra aba', () => {
  const guarda = armazenamento(), uma = abrir({ leads: LOJAS, guarda }), outra = abrir({ leads: LOJAS, guarda });
  uma.fazer("mover('1', 'abordado')");
  outra.fazer("mover('1', 'ganhou')");
  uma.desfazer();
  assert.deepEqual([uma.r(1).status, uma.aviso()], ['ganhou', 'Esta empresa mudou depois disso, então nada foi desfeito.']);
  uma.nota(2, 'minha');
  outra.nota(2, 'da outra aba');
  uma.desfazer();
  assert.deepEqual(abrir({ leads: LOJAS, guarda }).notas(2), ['da outra aba'], 'nota não atrapalha nota');
  abrirCopia(uma, { ...uma.ver('paraCopia()'), leads: Object.fromEntries([2, 3].map(id => [id, { id: `${id}`, nome: LOJAS[id - 1].nome, quem: uma.ver(`quemE(empresa(${id}))`), status: 'proposta', notes: [], activity: [] }])) });
  outra.fazer("mover('2', 'ganhou')");
  uma.desfazer();
  assert.deepEqual([[2, 3].map(id => uma.r(id).status), uma.aviso()], [['ganhou', 'novo'], 'Desfeito. 1 empresa mudou depois e ficou como está.']);
});

/* ---------- O dia de trabalho ---------- */
test('abordar marca o primeiro retorno para amanhã, e o terceiro follow-up encerra', () => {
  const crm = abrir({ leads: LOJAS });
  crm.fazer("mover('1', 'abordado')");
  assert.deepEqual([crm.r(1).proximo_passo_em, crm.r(1).proximo_passo_tipo], ['2026-12-24', 'Follow-up 1']);
  crm.fazer("registrarFollowup('1')");
  assert.deepEqual([crm.r(1).followup_num, crm.r(1).proximo_passo_em, crm.r(1).proximo_passo_tipo], [1, '2026-12-25', 'Follow-up 2']);
  crm.fazer("registrarFollowup('1'); registrarFollowup('1')");
  assert.deepEqual([crm.r(1).status, crm.r(1).followup_num, crm.r(1).proximo_passo_em], ['sem_resposta', 3, '']);
  crm.fazer("registrarFollowup('1')");
  assert.equal(crm.r(1).followup_num, 3);
  assert.deepEqual(crm.r(1).activity.map(a => a.msg), ['Movido de Abordado para Sem resposta', 'Follow-up 3 registrado', 'Follow-up 2 registrado', 'Follow-up 1 registrado', 'Movido de Novo para Abordado']);
});

test('agendado e proposta mantêm o combinado; as outras etapas limpam', () => {
  const crm = abrir({ leads: LOJAS });
  crm.fazer("guardarPasso('1', '2026-12-28', ' Reunião ', 'levar proposta'); mover('1', 'agendado'); mover('1', 'proposta')");
  assert.deepEqual([crm.r(1).proximo_passo_em, crm.r(1).proximo_passo_tipo, crm.r(1).proximo_passo_nota], ['2026-12-28', 'Reunião', 'levar proposta']);
  crm.fazer("mover('1', 'ganhou')");
  assert.deepEqual([crm.r(1).proximo_passo_em, crm.r(1).proximo_passo_tipo, crm.r(1).proximo_passo_nota], ['', '', '']);
});

test('salvar o próximo passo encerra o texto começado, e adiar não mexe nele', () => {
  const crm = abrir({ leads: LOJAS });
  crm.fazer("rascunhar('1', 'tipo', 'Reunião'); adiar('1', 1)");
  assert.deepEqual(crm.r(1).rascunho, { tipo: 'Reunião' });
  crm.fazer("guardarPasso('1', '2026-12-28', 'Reunião', '', true)");
  assert.equal(crm.r(1).rascunho, undefined);
});

test('perder pede o motivo antes de mover, e sair de Perdeu limpa o motivo', () => {
  const crm = abrir({ leads: LOJAS });
  crm.fazer("mover('1', 'perdeu')");
  assert.equal(crm.r(1).status, 'novo');
  assert.deepEqual(crm.janelas, [['motivo', '1']]);
  crm.fazer("mover('1', 'perdeu', 'Sem orçamento')");
  assert.deepEqual([crm.r(1).status, crm.r(1).motivo_perda, crm.r(1).activity[0].msg], ['perdeu', 'Sem orçamento', 'Motivo da perda: Sem orçamento']);
  crm.fazer("mover('1', 'respondeu')");
  assert.equal(crm.r(1).motivo_perda, '');
});

test('desfazer devolve tudo como estava', () => {
  const crm = daVersao1();
  crm.trazerV1();
  for (const acao of ["mover('4', 'ganhou')", "registrarFollowup('4')", "adiar('4', 1)", "concluirPasso('4')", "mover('9', 'respondeu')"]) {
    const antes = [crm.estado(4), crm.estado(9)];
    crm.fazer(acao);
    assert.notDeepEqual([crm.estado(4), crm.estado(9)], antes, acao);
    crm.desfazer();
    assert.deepEqual([crm.estado(4), crm.estado(9)], antes, `desfazer ${acao}`);
  }
});

test('abrir o WhatsApp não muda a etapa sozinho: pergunta antes', () => {
  const crm = abrir({ leads: LOJAS });
  crm.fazer("abriuZap('1')");
  assert.equal(crm.r(1).status, 'novo');
  crm.avisos.at(-1).botoes[0].acao();
  assert.equal(crm.r(1).status, 'abordado');
});

test('Hoje junta os atrasados, e adiar não conta como resolvida', () => {
  const crm = abrir({ leads: LOJAS });
  crm.fazer("guardarPasso('1', '2026-12-20', 'Ligar', ''); guardarPasso('2', '2026-12-23', 'Ligar', ''); guardarPasso('3', '2026-12-24', 'Ligar', '')");
  assert.deepEqual(crm.ver('filaDeHoje().map(l => l.id)'), ['1', '2']);
  crm.fazer("adiar('1', 1)");
  assert.deepEqual([crm.ver('filaDeHoje().map(l => l.id)'), crm.ver('feitasHoje().length'), crm.r(1).proximo_passo_em], [['2'], 0, '2026-12-24']);
});

test('data que não existe no calendário não vale, e daqui a um mês é o mesmo dia do mês seguinte', () => {
  const crm = abrir(), casos = { '2026-01-15': '2026-02-15', '2026-01-31': '2026-02-28', '2028-01-31': '2028-02-29', '2026-12-24': '2027-01-24' };
  for (const [de, para] of Object.entries(casos)) assert.equal(crm.ver(`mesQueVem('${de}')`), para);
  assert.deepEqual(['2026-02-30', '2026-13-01', '30/02/2026', '', null, '2028-02-29', '2026-12-24T10:00:00'].map(d => crm.ver(`!!dataValida(${JSON.stringify(d)})`)), [false, false, false, false, false, true, true]);
});

/* ---------- Mensagens ---------- */
const comRascunho = (message, quando = '2026-12-20T10:00:00+00:00') => [loja(1, 'Padaria Trigalume', { outreach_generated_at: quando, outreach_drafts: [{ variant: 'direta', message, valid: true, lead_name: 'Padaria Trigalume' }] })];
test('rascunho gerado de novo pede aprovação de novo, e o texto que a pessoa escreveu continua à mão', () => {
  const vale = crm => crm.ver("[mensagem(EMPRESAS[0], 'direta')].map(m => [m.situacao, m.texto, m.anterior])[0]"), antes = abrir({ leads: comRascunho('Olá, primeira campanha.') });
  antes.fazer("escreverMensagem('1', 'direta', 'Olá, Ana. Meu texto.'); aprovarMensagem('1', 'direta')");
  assert.deepEqual(vale(antes), ['aprovado', 'Olá, Ana. Meu texto.', '']);
  assert.deepEqual(vale(abrir({ leads: comRascunho('Olá, primeira campanha.'), salvo: antes.salvo() })), ['aprovado', 'Olá, Ana. Meu texto.', '']);
  const nova = abrir({ leads: comRascunho('Olá, segunda campanha.', '2026-12-24T09:00:00+00:00'), salvo: antes.salvo(), gerado: DEPOIS, agora: '2026-12-24T10:00:00' });
  assert.deepEqual(vale(nova), ['rascunho', 'Olá, segunda campanha.', 'Olá, Ana. Meu texto.']);
  nova.fazer("aprovarMensagem('1', 'direta')");
  assert.deepEqual(vale(nova), ['aprovado', 'Olá, segunda campanha.', 'Olá, Ana. Meu texto.']);
  const v1 = { leads: { 1: { status: 'novo', notes: [], activity: [], outreach_state: { direta: { status: 'aprovado', text: 'Aprovado na versão 1.', approved_at: Date.parse('2026-12-21T10:00:00Z') } } } } };
  for (const [quando, frase, sai] of [['2026-12-20T10:00:00+00:00', 'Olá, segunda campanha.', ['aprovado', 'Aprovado na versão 1.', '']],
    ['2026-12-22T10:00:00+00:00', 'Olá, segunda campanha.', ['rascunho', 'Olá, segunda campanha.', 'Aprovado na versão 1.']],
    ['2026-12-22T10:00:00+00:00', 'Aprovado na versão 1.', ['rascunho', 'Aprovado na versão 1.', '']]]) { // a campanha nova repetiu a frase: aprova de novo
    const crm = abrir({ leads: comRascunho(frase, quando), v1 });
    crm.trazerV1();
    assert.deepEqual(vale(crm), sai);
  }
});

test('a mesma mensagem editada em duas abas: fica a última, e a outra continua à mão', async () => {
  const nav = navegador({ leads: comRascunho('Olá, tudo bem?') }), uma = nav.aba(), outra = nav.aba();
  await outra.crm.passar(1000);
  outra.crm.fazer("escreverMensagem('1', 'direta', 'Escrita por último.')");
  uma.crm.fazer("escreverMensagem('1', 'direta', 'Escrita antes.')");
  nav.assentar();
  for (const { crm } of nav.abas) assert.deepEqual(crm.ver("[mensagem(EMPRESAS[0], 'direta')].map(m => [m.situacao, m.texto, m.anterior])[0]"), ['editado', 'Escrita por último.', 'Escrita antes.']);
});

test('a campanha mudou e a IA escreveu a mesma frase: o texto aprovado era da campanha antiga', () => {
  const da = hash => comRascunho('Olá, tudo bem?').map(l => ({ ...l, outreach_context_hash: hash })), crm = abrir({ leads: da('primeira') });
  const vale = c => c.ver("[mensagem(EMPRESAS[0], 'direta')].map(m => [m.situacao, m.texto, m.anterior])[0]");
  crm.fazer("escreverMensagem('1', 'direta', 'Só para a primeira campanha.'); aprovarMensagem('1', 'direta')");
  assert.deepEqual(vale(abrir({ leads: da('primeira'), salvo: crm.salvo() })), ['aprovado', 'Só para a primeira campanha.', '']);
  assert.deepEqual(vale(abrir({ leads: da('segunda'), salvo: crm.salvo() })), ['rascunho', 'Olá, tudo bem?', 'Só para a primeira campanha.']);
  const semMexer = abrir({ leads: da('primeira') });
  semMexer.fazer("aprovarMensagem('1', 'direta')");
  assert.deepEqual(vale(abrir({ leads: da('primeira'), salvo: semMexer.salvo() })), ['aprovado', 'Olá, tudo bem?', '']);
  assert.deepEqual(vale(abrir({ leads: da('segunda'), salvo: semMexer.salvo() })), ['rascunho', 'Olá, tudo bem?', ''], 'aprovada sem mexer também era da outra campanha');
});

/* ---------- Guardar ---------- */
test('sem espaço para tudo, guarda ao menos etapas e notas, e avisa quando nem isso cabe', () => {
  const leads = [loja(1, 'Padaria Trigalume', { proposta_valor: 'x'.repeat(5000) })], apertado = abrir({ leads, limite: 3000 });
  apertado.fazer("mover('1', 'respondeu')");
  assert.deepEqual([apertado.salvo().leads[1].status, apertado.salvo().leads[1].empresa, apertado.ver('semGravar')], ['respondeu', undefined, false]);
  const trocou = abrir({ leads: [loja(9, 'Cafeteria Grãoluar')], salvo: apertado.salvo(), gerado: DEPOIS });
  assert.deepEqual(trocou.daEmpresa('Padaria Trigalume').map(r => [r.antes, r.status]), [[true, 'respondeu']], 'a lista mudou: a conversa continua à vista, com o nome da empresa');
  const cheio = abrir({ leads, limite: 10 });
  cheio.fazer("mover('1', 'respondeu')");
  assert.deepEqual([cheio.ver('semGravar'), cheio.r(1).status], [true, 'respondeu'], 'segue valendo na tela');
  cheio.guarda.limite = Infinity;
  cheio.nota(1, 'abriu espaço');
  assert.deepEqual([cheio.ver('semGravar'), cheio.salvo().leads[1].status], [false, 'respondeu']);
});

test('a mudança coube no estado e não coube sozinha: se outra aba grava por cima, ela volta', () => {
  const nav = navegador({ leads: LOJAS }), uma = nav.aba(), outra = nav.aba();
  uma.guarda.recusa = k => k.startsWith('invictus_lance:');
  uma.crm.nota(1, 'só no estado');
  assert.deepEqual([uma.crm.ver('semGravar'), uma.crm.ver('apertado')], [false, true], 'está guardada, por um fio');
  assert.deepEqual([uma.crm.aviso(), [...uma.crm.avisos.at(-1).botoes].map(b => b.nome)], ['Está na tela, mas este navegador ficou sem espaço para guardar com segurança.', ['Salvar cópia agora', 'Desfazer']], 'o aviso não diz que salvou, e traz o botão da cópia');
  outra.crm.nota(2, 'por cima');
  while (nav.sair(uma));
  nav.assentar();
  assert.deepEqual([uma.crm.notas(1), uma.crm.notas(2)], [['só no estado'], ['por cima']]);
  uma.crm.fazer('guardarRascunho()'); // o que a página faz ao fechar
  nav.fechar(uma);
  const { crm } = nav.aba();
  assert.deepEqual([crm.notas(1), crm.notas(2)], [['só no estado'], ['por cima']]);
});

test('a mudança coube só no estado, e a outra aba já seguiu dela: ela não volta como dúvida', () => {
  const nav = navegador({ leads: LOJAS }), uma = nav.aba(), outra = nav.aba();
  uma.guarda.recusa = k => k.startsWith('invictus_lance:');
  uma.crm.fazer("mover('1', 'ganhou')");
  nav.assentar();
  outra.crm.fazer("mover('1', 'respondeu')");
  nav.assentar();
  for (const { crm } of nav.abas) assert.deepEqual([crm.r(1).status, crm.ver('emDuvida().length')], ['respondeu', 0]);
});

test('o texto começado não ocupa um lugar por pausa, e se a continuação não couber fica o que já estava guardado', async () => {
  const crm = abrir({ leads: LOJAS }), escrever = async n => { crm.fazer(`rascunhar('1', 'nota-nova', '${'a'.repeat(n)}')`); await crm.passar(700); };
  crm.guarda.recusa = k => !k.startsWith('invictus_lance:');
  for (let n = 1; n <= 30; n++) await escrever(n);
  assert.equal(crm.lances().length, 2, 'o primeiro, com os dados da empresa, e o último');
  crm.guarda.limite = crm.guarda.ocupado();
  await escrever(60);
  assert.deepEqual([crm.ver('semGravar'), abrir({ leads: LOJAS, guarda: crm.guarda }).r(1).rascunho['nota-nova'].length], [true, 30]);
  crm.guarda.limite = Infinity;
  crm.fazer('guardarRascunho()');
  assert.deepEqual([crm.ver('semGravar'), crm.lances().length, abrir({ leads: LOJAS, guarda: crm.guarda }).r(1).rascunho['nota-nova'].length], [false, 2, 60]);
});

test('a lista do que já entrou no estado não guarda o que já saiu do navegador', async () => {
  const nav = navegador({ leads: LOJAS }), uma = nav.aba(), outra = nav.aba();
  for (let n = 1; n <= 5; n++) uma.crm.nota(1, `nota ${n}`);
  nav.assentar();
  for (const { crm } of nav.abas) await crm.passar(2 * 36e5);
  for (let n = 6; n <= 230; n++) uma.crm.nota(1, `nota ${n}`);
  outra.crm.nota(2, 'no mesmo instante'); // grava por cima, ainda contando as cinco primeiras, que já saíram
  nav.assentar();
  uma.crm.nota(3, 'a última');
  const existem = uma.crm.lances();
  assert.deepEqual(uma.crm.salvo().contados.filter(id => !existem.some(k => k.endsWith(id))), []);
  assert.deepEqual([1, 2, 3].map(id => uma.crm.notas(id).length), [230, 1, 1]);
});

test('enquanto o estado inteiro não couber, nenhuma mudança sai do navegador, nem horas depois', async () => {
  const crm = abrir({ leads: LOJAS }), reaberto = () => abrir({ leads: LOJAS, guarda: crm.guarda }).notas(1).length;
  crm.guarda.recusa = k => !k.startsWith('invictus_lance:');
  for (let n = 1; n <= 130; n++) { crm.nota(1, `nota ${n}`); await crm.passar(60000); }
  assert.deepEqual([crm.ver('semGravar'), crm.lances().length, reaberto()], [false, 130, 130]);
  crm.guarda.recusa = () => false;
  for (const texto of ['agora coube', 'e mais uma']) crm.nota(1, texto);
  assert.deepEqual([crm.lances().length, reaberto()], [101, 132]);
});

test('o que não dá para ler fica guardado à parte, e o CRM abre assim mesmo', () => {
  const minha = `invictus_crm:${AGENCIA}`, cortado = '{"leads": {"1": {"sta', crm = abrir({ leads: LOJAS, chaves: { [minha]: cortado, invictus_crm: '{"leads": [' } });
  assert.equal(crm.r(1).status, 'novo');
  assert.equal(crm.guarda[`${minha}_ilegivel`], cortado);
  const cheio = abrir({ leads: LOJAS, chaves: { [minha]: cortado }, limite: 10 }); // nem a cópia coube
  cheio.guarda.limite = Infinity;
  cheio.nota(1, 'de agora');
  assert.equal(cheio.guarda[minha], cortado, 'sem cópia, ninguém grava por cima');
  const reaberto = abrir({ leads: LOJAS, guarda: cheio.guarda });
  assert.deepEqual([reaberto.notas(1), reaberto.guarda[`${minha}_ilegivel`]], [['de agora'], cortado]);
});

test('dado estranho não derruba a tela', () => {
  const crm = abrir({
    leads: [loja(1, '???', { rapport_humano: 'veio como texto', gancho_dor: null, instagram: 'texto', socios_cnpj: {}, dono: {}, bairro: ['Centro', 'Alto'] }), loja(1, 'Número repetido', { socios_cnpj: ['Ana Exemplo', { nome: 'Bia Exemplo', cargo: {} }] }), { nome: 'Só o nome' }],
    salvo: { leads: { 1: { quem: { nome: 'numero repetido', cidade: 'vila inventada' }, status: 'etapa-que-nao-existe', notes: ['texto solto', { t: 'x', text: 7 }], activity: null, followup_num: '2', proximo_passo_em: 'ontem', outreach_state: 'x' } } },
  });
  assert.deepEqual(crm.ver('EMPRESAS.map(l => l.nome)'), ['Empresa sem nome', 'Número repetido', 'Só o nome']);
  assert.equal(new Set(crm.ver('EMPRESAS.map(l => l.id)')).size, 3);
  const [r] = crm.daEmpresa('Número repetido');
  assert.deepEqual([r.status, r.notes, r.activity, r.followup_num, r.proximo_passo_em, r.outreach_state], ['novo', [{ t: 0, text: '7', msg: '7' }], [], 2, '', {}]);
  assert.deepEqual(crm.ver('[EMPRESAS[0].rapport_humano, EMPRESAS[0].socios_cnpj, EMPRESAS[0].dono, EMPRESAS[0].bairro, EMPRESAS[1].socios_cnpj]'), [['veio como texto'], [], '', 'Centro, Alto', [{ nome: 'Ana Exemplo' }, { nome: 'Bia Exemplo', cargo: '' }]]);
});

test('a demonstração anda com o calendário e não toca nos dados de verdade', () => {
  const leads = [loja(1, 'Padaria Trigalume', { status: 'abordado', proximo_passo_em: '2026-06-11', activity: [{ t: new Date('2026-06-09T09:00:00').getTime(), type: 'status', msg: 'Movido de Novo para Abordado' }] })];
  const crm = abrir({ leads, demonstracao: true, gerado: '2026-06-10T08:00:00', v1: V1, salvo: { leads: {} } }), antes = copia(crm.guarda);
  assert.equal(crm.r(1).proximo_passo_em, '2026-12-24', 'um dia depois do dia em que se abre');
  assert.equal(new Date(crm.r(1).activity[0].t).getDate(), 22);
  crm.fazer("mover('1', 'respondeu')");
  assert.deepEqual([crm.salvo('invictus_crm_demonstracao').leads[1].status, crm.ver('v1PorConferir()')], ['respondeu', false]);
  const dela = k => k === 'invictus_crm_demonstracao' || k.startsWith('invictus_lance:invictus_crm_demonstracao:');
  assert.deepEqual(Object.fromEntries(Object.entries(crm.guarda).filter(([k]) => !dela(k))), antes);
});

test('zerar baixa uma cópia antes, confere o número, e o Desfazer ou a cópia trazem tudo de volta', async () => {
  const crm = daVersao1();
  crm.trazerV1();
  const antes = crm.ver('paraCopia()');
  await crm.fazer('zerarMesmo(7)');
  assert.deepEqual([crm.janelas.at(-1), crm.copias.length, crm.emAndamento().length], [['zerar', true], 0, 8], 'mudou enquanto a janela estava aberta: mostra o número novo');
  await crm.fazer('zerarMesmo(8)');
  assert.deepEqual([crm.emAndamento(), crm.aviso(), crm.copias[0].leads], [[], 'Andamento zerado.', antes.leads]);
  assert.deepEqual([abrir({ leads: ESTADO_141.leads, guarda: crm.guarda }).ver('v1PorConferir()'), crm.salvo().theme], [false, 'dark'], 'zerou de propósito: a versão 1 não volta a perguntar');
  crm.desfazer();
  confereV1(crm);
  await crm.fazer('zerarMesmo(8)');
  abrirCopia(crm, crm.copias[1]);
  confereV1(crm);
});

test('antes de zerar, uma cópia fica no próprio navegador; sem espaço para ela, nada é zerado', async () => {
  const crm = abrir({ leads: LOJAS });
  crm.nota(1, 'combinado');
  crm.fazer("mover('1', 'ganhou'); rascunhar('2', 'nota-nova', 'comecei a escrever'); guardarRascunho()");
  crm.guarda.limite = 300;
  await crm.fazer('zerarMesmo(2)');
  assert.deepEqual([crm.r(1).status, crm.janelas.at(-1)[0], crm.copias.length, crm.ver('zerados().length')], ['ganhou', 'recado', 0, 0]);
  const leva = dados => crm.ver(`JSON.stringify(paraCopia(${dados})).length`);
  crm.guarda.limite = crm.guarda.ocupado() + (leva(2) + leva(0)) / 2; // só cabe sem os dados das empresas
  await crm.fazer('zerarMesmo(2)');
  assert.deepEqual([crm.emAndamento(), crm.ver('temAndamento(reg(2)) || !!reg(2).rascunho'), crm.ver('zerados().length')], [[], false, 1]);
  const depois = abrir({ leads: LOJAS, guarda: crm.guarda }); // fechou e abriu: o botão Desfazer já não existe
  depois.fazer('juntarCopia(zerados()[0].copia)');
  assert.deepEqual([depois.r(1).status, depois.notas(1), depois.r(2).rascunho], ['ganhou', ['combinado'], { 'nota-nova': 'comecei a escrever' }]);
});

test('zerar duas vezes no mesmo instante guarda as duas cópias, e apagar a cópia tira mesmo a conversa do navegador', async () => {
  const crm = abrir({ leads: LOJAS });
  for (const texto of ['a primeira conversa', 'a segunda conversa']) { // uma nota, um texto pela metade, um próximo passo, um motivo e uma mensagem que nem foi aprovada
    crm.fazer(`rascunhar('2', 'nota-nova', '${texto} pela metade'); guardarRascunho(); escreverMensagem('3', 'direta', '${texto} por mensagem')`);
    crm.fazer(`guardarPasso('2', '2026-12-30', 'Falar', '${texto} no próximo passo'); mover('3', 'perdeu', '${texto} como motivo')`);
    crm.nota(1, texto);
    await crm.fazer('zerarMesmo(3)');
  }
  const copias = crm.ver('zerados()');
  assert.deepEqual(copias.flatMap(x => x.copia.registros.flatMap(r => r.notes.map(n => n.text))).sort(), ['a primeira conversa', 'a segunda conversa']);
  const estranho = `${crm.ver('LANCE')}zzz`; // de uma versão que ainda não existe: não abre aqui, e não é daqui para limpar
  crm.guarda.setItem(estranho, 'não é JSON');
  for (const { chave } of copias) crm.fazer(`apagarZerado('${chave}')`);
  assert.doesNotMatch(JSON.stringify(crm.guarda), /conversa/);
  assert.equal(crm.guarda.getItem(estranho), 'não é JSON');
  assert.deepEqual(abrir({ leads: LOJAS, guarda: crm.guarda }).emAndamento(), []);
  crm.desfazer();
  assert.equal(crm.ver('zerados().length'), 1, 'apagou sem querer: ainda dá para desfazer');
});

test('apagar uma cópia antiga não leva a nota que a outra aba ainda não viu', async () => {
  for (const digitou of [false, true]) { // digitada na ficha, a nota passa antes pelo texto começado
    const nav = navegador({ leads: LOJAS }), uma = nav.aba();
    uma.crm.nota(1, 'a conversa antiga');
    await uma.crm.fazer('zerarMesmo(1)');
    nav.assentar();
    const outra = nav.aba();
    if (digitou) uma.crm.fazer("rascunhar('1', 'nota-nova', 'a nota de agora ')");
    uma.crm.fazer("mudar('1', r => { r.notes.unshift({ t: Date.now(), text: 'a nota de agora', type: 'note', msg: 'a nota de agora' }); esquecerRascunho(r, 'nota-nova'); }, 'Nota salva.'); mover('3', 'respondeu')");
    for (const versao of ['primeira', 'segunda']) uma.crm.fazer(`escreverMensagem('2', 'direta', 'a ${versao} versão')`); // editar uma mensagem não deixa linha no histórico
    uma.crm.fazer(`apagarZerado('${uma.crm.ver('zerados()')[0].chave}')`);
    outra.crm.fazer("mover('2', 'ganhou')"); // não soube de nada disso, e grava por cima
    while (nav.sair(uma));
    while (nav.sair(outra));
    nav.assentar();
    for (const { crm } of [...nav.abas, nav.aba()]) assert.deepEqual([crm.notas(1), crm.r(2).status, crm.r(2).outreach_state.direta?.text, crm.r(3).status], [['a nota de agora'], 'ganhou', 'a segunda versão', 'respondeu'], `digitou: ${digitou}`);
    assert.doesNotMatch(JSON.stringify(nav.guardado), /antiga/);
  }
});

test('apagar a cópia não leva a nota nem a etapa de uma aba que ainda via a conversa zerada', async () => {
  const nav = navegador({ leads: LOJAS }), [uma, atrasada, outra] = [nav.aba(), nav.aba(), nav.aba()];
  uma.crm.fazer("mover('1', 'respondeu')");
  nav.assentar();
  await uma.crm.fazer('zerarMesmo(1)');
  atrasada.crm.fazer("mover('1', 'abordado')");
  atrasada.crm.nota(1, 'sem saber que zerou'); // vai junto com as trocas de etapa que ela ainda via
  while (nav.sair(atrasada));
  while (nav.chegar(uma));
  uma.crm.fazer(`apagarZerado('${uma.crm.ver('zerados()')[0].chave}')`);
  while (nav.sair(uma));
  outra.crm.nota(2, 'sem saber de nada'); // grava o que ela tem por cima de tudo
  while (nav.sair(outra));
  nav.assentar();
  for (const { crm } of [...nav.abas, nav.aba()]) assert.deepEqual([crm.r(1).status, crm.notas(1), crm.notas(2)], ['abordado', ['sem saber que zerou'], ['sem saber de nada']]);
});

test('apagar a cópia limpa por dentro a mudança que mistura o que fica com o que já saiu', async () => {
  const nav = navegador({ leads: LOJAS }), uma = nav.aba(), outra = nav.aba();
  uma.crm.nota(3, 'só para haver uma cópia');
  await uma.crm.fazer('zerarMesmo(1)');
  nav.assentar();
  uma.crm.fazer(`mexer('1', r => {
    const linhas = tipo => ['o que fica', 'o que saiu'].map((x, i) => ({ t: Date.now() - i, type: 'note', msg: x, ...tipo && { text: x } }));
    Object.assign(r, { notes: linhas(true), activity: linhas(), motivo_perda: 'o que saiu', proximo_passo_em: '2026-12-30', proximo_passo_tipo: 'o que fica', proximo_passo_nota: 'o que saiu' });
    r.outreach_state = { direta: { text: 'o que fica', antes: 'o que saiu', status: 'editado', t: 2 }, curta: { text: 'o que saiu', status: 'editado', t: 1 } };
    r.rascunho = { 'nota-nova': 'o que saiu', motivo: 'o que fica' };
  })`);
  uma.crm.fazer(`mexer('1', r => {
    for (const lista of ['notes', 'activity']) r[lista] = r[lista].filter(x => x.msg !== 'o que saiu');
    Object.assign(r, { motivo_perda: '', proximo_passo_nota: '', outreach_state: { direta: { text: 'o que fica', status: 'editado', t: 2 } }, rascunho: { motivo: 'o que fica' } });
  })`);
  uma.crm.fazer(`apagarZerado('${uma.crm.ver('zerados()')[0].chave}')`);
  outra.crm.nota(2, 'sem saber de nada');
  while (nav.sair(uma));
  while (nav.sair(outra));
  nav.assentar();
  assert.doesNotMatch(JSON.stringify(nav.guardado), /o que saiu/);
  for (const { crm } of [...nav.abas, nav.aba()]) {
    const r = crm.r(1), fica = 'o que fica';
    assert.deepEqual([crm.notas(1), r.activity.map(a => a.msg).join(), r.proximo_passo_tipo, r.outreach_state.direta?.text, r.rascunho?.motivo, crm.notas(2)], [[fica], fica, fica, fica, fica, ['sem saber de nada']]);
  }
});

/* Uma aba zera e apaga a cópia enquanto as outras, atrasadas, continuam escrevendo. Zerar só tira o que aquela aba via, e apagar
   a cópia só tira o que já não está no CRM. Nota e mensagem novas ficam em todas as abas, e no fim zerar e apagar não deixa texto. */
for (const quantas of [2, 3]) test(`${quantas} abas escrevendo enquanto uma zera e apaga a cópia: o novo fica, o que saiu some`, async () => {
  for (let semente = 1; semente <= 30; semente++) {
    const nav = navegador({ leads: LOJAS }), sorte = sorteio(semente), notas = new Set(), mensagens = {};
    for (let i = 0; i < quantas; i++) nav.aba();
    for (let i = 0; i < 60; i++) {
      const a = nav.abas[sorte(quantas)], id = 1 + sorte(3), texto = `nota ${i}`, vez = sorte(13);
      for (const { crm } of nav.abas) await crm.passar(100);
      if (vez < 3) {
        if (sorte(2)) a.crm.fazer(`rascunhar('${id}', 'nota-nova', '${texto} ')`); // na ficha, a nota passa antes pelo texto começado
        a.crm.fazer(`mudar('${id}', r => { r.notes.unshift({ t: Date.now(), text: '${texto}', type: 'note', msg: '${texto}' }); esquecerRascunho(r, 'nota-nova'); }, 'Nota salva.')`);
        notas.add(texto);
      }
      if (vez === 3) a.crm.fazer(`rascunhar('${id}', 'nota-nova', 'começo ${i}')`);
      if (vez === 4) {
        a.crm.fazer(`escreverMensagem('${id}', 'direta', 'mensagem ${i}')`);
        mensagens[id] = nav.abas.every(x => x === a || !x.crm.r(id).outreach_state.direta) && `mensagem ${i}`; // duas pessoas na mesma mensagem é outro teste
      }
      if (vez > 4 && vez < 9) nav[vez > 6 ? 'chegar' : 'sair'](a);
      if (vez === 9 && sorte(2)) {
        a.crm.fazer('atualizar()');
        for (const n of [1, 2, 3].flatMap(x => [...a.crm.notas(x)])) notas.delete(n);
        for (const x of [1, 2, 3]) delete mensagens[x];
        await a.crm.fazer('zerarMesmo(paraZerar().length)');
      }
      if (vez > 10) for (const { chave } of a.crm.ver('zerados()')) a.crm.fazer(`apagarZerado('${chave}')`);
    }
    for (const { crm } of nav.abas) { await crm.passar(700); crm.fazer('guardarRascunho()'); }
    nav.assentar();
    const nova = nav.aba().crm;
    for (const { crm } of nav.abas) {
      const tem = [1, 2, 3].flatMap(id => [...crm.notas(id)]);
      assert.deepEqual([...notas].filter(n => !tem.includes(n)), [], `semente ${semente}: sumiu nota`);
      for (const id of [1, 2, 3]) if (mensagens[id]) assert.equal(crm.r(id).outreach_state.direta?.text, mensagens[id], `semente ${semente}: sumiu mensagem`);
    }
    await nova.fazer('zerarMesmo(paraZerar().length)');
    for (const { chave } of nova.ver('zerados()')) nova.fazer(`apagarZerado('${chave}')`);
    nav.assentar();
    assert.doesNotMatch(JSON.stringify(nav.guardado), /(nota|mensagem|começo) \d/, `semente ${semente}: sobrou texto`);
  }
});

test('zerar vale também para o andamento que veio na lista, até a busca seguinte', async () => {
  const leads = [loja(1, 'Padaria Trigalume', { status: 'respondeu' })], crm = abrir({ leads });
  assert.equal(crm.r(1).status, 'respondeu');
  await crm.fazer('zerarMesmo(1)');
  assert.equal(abrir({ leads, guarda: crm.guarda }).r(1).status, 'novo');
  assert.equal(abrir({ leads, guarda: crm.guarda, gerado: DEPOIS }).r(1).status, 'respondeu');
  const antigo = daVersao1(); // zerou sem nunca ter respondido sobre a versão 1
  antigo.fazer("mover('2', 'abordado')");
  await antigo.fazer('zerarMesmo(1)');
  const depois = abrir({ leads: ESTADO_141.leads, guarda: antigo.guarda });
  assert.deepEqual([depois.ver('v1PorConferir()'), depois.ver('daV1().length'), depois.emAndamento()], [false, 8, []], 'não insiste, e o menu continua com elas');
});

test('recomeçar a demonstração devolve o andamento de exemplo, e o Desfazer volta atrás', async () => {
  const crm = abrir({ leads: [loja(1, 'Padaria Trigalume', { status: 'respondeu' })], demonstracao: true });
  crm.fazer("mover('1', 'ganhou')");
  await crm.fazer('zerarMesmo(1)');
  assert.deepEqual([crm.r(1).status, crm.copias.length], ['respondeu', 0]);
  crm.desfazer();
  assert.equal(crm.r(1).status, 'ganhou');
});

/* ---------- Texto que vem da internet ---------- */
test('texto raspado não vira marcação nem link perigoso', () => {
  const crm = abrir();
  assert.equal(crm.fazer("html`<p title=\"${'\"><script>'}\">${'<b>a</b>'}${false}${null}${['x', html`<i>y</i>`]}</p>`.s"), '<p title="&quot;&gt;&lt;script&gt;">&lt;b&gt;a&lt;/b&gt;x<i>y</i></p>');
  const casos = { 'https://exemplo.test/a?b=1': 'https://exemplo.test/a?b=1', 'exemplo.test/a': 'https://exemplo.test/a', 'javascript:alert(1)': '', 'data:text/html,x': '', ' JaVaScRiPt:alert(1)': '', 'sem site': '', '': '' };
  for (const [veio, sai] of Object.entries(casos)) assert.equal(crm.ver(`endereco(${JSON.stringify(veio)})`), sai, veio);
});

test('o link do WhatsApp ganha o 55 quando falta e some quando o número não serve', () => {
  const crm = abrir(), zap = l => crm.ver(`zap(${JSON.stringify(l)}, 'Oi, tudo bem?')`);
  assert.equal(zap({ whatsapp_numero: '(00) 90000-0001' }), 'https://wa.me/5500900000001?text=Oi%2C%20tudo%20bem%3F');
  assert.equal(zap({ whatsapp_numero: '5500900000001' }), 'https://wa.me/5500900000001?text=Oi%2C%20tudo%20bem%3F');
  assert.equal(zap({ whatsapp_wa_me: 'https://wa.me/5500900000001' }), 'https://wa.me/5500900000001?text=Oi%2C%20tudo%20bem%3F');
  assert.equal(zap({ whatsapp_numero: '1234' }), '');
});

/* ---------- As fachadas ---------- */
test('cada ramo ganha o desenho certo na fachada', () => {
  const crm = abrir(), desenho = nome => crm.ver(`insigniaDe(${JSON.stringify(nome)}) || ''`);
  const iguais = [['Floricultura Folhastro', 'Jardinagem Verde'], ['Padaria Trigalume', 'Panificadora Sol'], ['Oficina Brumazul', 'Mecânica Boa'], ['Clínica de Pneumologia', 'Farmácia Central', 'Ortopedia Passo Firme'], ['Ateliê de Cerâmica', 'Olaria Barro'], ['Escola de Música Solfejar', 'Violão e Cia']];
  for (const [um, ...outros] of iguais) { assert.ok(desenho(um), um); for (const outro of outros) assert.equal(desenho(outro), desenho(um), `${outro} como ${um}`); }
  for (const nome of ['Consultoria Horizonte', 'Automação Predial Alfa', 'Motorista Particular Sousa', 'Engenho Digital', 'Livre Expressão']) assert.equal(desenho(nome), '', `${nome} não tem desenho próprio`);
  for (const [um, outro] of [['Clínica de Pneumologia', 'Pneus Rodabem'], ['Florianópolis Turismo', 'Floricultura Folhastro']]) assert.notEqual(desenho(um), desenho(outro), `${um} não é ${outro}`);
});

test('a mesma empresa tem sempre a mesma fachada, e a sem nome não ganha letreiro', () => {
  const crm = abrir();
  assert.deepEqual(crm.ver("planta('Padaria Trigalume')"), abrir().ver("planta('Padaria Trigalume')"));
  assert.equal(crm.ver("letreiro('Padaria Trigalume')"), 'Trigalume');
  assert.equal(crm.ver('letreiro(SEM_NOME)'), '');
});
