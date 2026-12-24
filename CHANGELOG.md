# Changelog

Todas as mudanças notáveis deste projeto são registradas aqui. O formato
segue [Keep a Changelog](https://keepachangelog.com/) e o projeto adere
ao [SemVer](https://semver.org/).

## [2.0.1] - 2026-12-24

### Corrigido
- Com mais de 1.000 empresas na nuvem, o `fase_sync_supabase.py` e o
  `consolidate_v2.py` leem todas. Antes, viam no máximo 1.000 e tratavam as
  outras como se não existissem. Se a leitura falhar no meio, o programa para e
  não grava nada.

## [2.0.0] - 2026-12-24

O CRM foi redesenhado do zero, em todas as telas, e funciona sem internet. Cada
empresa virou uma lojinha que ganha cor conforme a conversa anda.

**Já usava a versão 1?** Antes de fazer outra busca, refaça a página com a mesma
lista e abra no navegador de sempre. Ela mostra todas as conversas antigas, cada
uma ao lado da empresa, e só traz as que você deixar marcadas. Nada é apagado.

### Adicionado
- **Hoje**, a tela que abre primeiro: a próxima conversa, a fila do dia e a
  agenda dos próximos sete dias.
- **Lista**, a tabela com ordem, etapa, cidade e filtros que mostram quantas
  empresas cada um tem.
- **Funil**: quantas empresas seguem de uma etapa para a outra, em qual contato
  elas respondem e por que se perde.
- **Desfazer**, no aviso que aparece depois de cada mudança ou com `Ctrl` + `Z`.
- **Cópia de segurança** em um arquivo, que abre em outro computador.
- **O que já foi zerado**, no menu ⋯. Antes de zerar, o CRM guarda uma cópia no
  próprio navegador, com as notas e até o texto que você ainda não tinha salvado.
  Ela fica lá até você apagar.
- Depois de abrir o WhatsApp, o CRM pergunta se a mensagem foi e, com um toque,
  muda a etapa ou conta o contato.
- Telas próprias para o celular, com botões do tamanho do dedo.
- Teclas para trocar de tela, passar de uma empresa para outra e mudar a etapa.
- Exemplo com 24 empresas inventadas, em todas as etapas. Eram seis.
- Testes das telas no Chromium, no Firefox e no motor do Safari, e testes do
  instalador.

### Alterado
- A página não busca mais nada na internet ao abrir. Antes, sem conexão, perdia
  as cores, as letras e o arrastar.
- **Baixar planilha** leva só as empresas do filtro. As colunas são separadas por
  ponto e vírgula, que o Excel em português abre direto, e um texto que comece
  como fórmula entra como texto.
- Com o Supabase, o topo mostra se tudo subiu. O que for feito sem conexão espera
  e sobe depois. Notas de dois aparelhos se juntam, em vez de uma apagar a outra.
  Se a etapa mudou nos dois, fica a mais avançada, e o CRM pergunta qual vale.
- Com a nuvem desligada, a página não leva o endereço nem a chave do Supabase.
- O instalador baixa só o navegador sem janela que o projeto usa e ocupa cerca de
  500 MB. Antes, o mesmo passo baixava dois navegadores.
- Os guias foram reescritos para quem nunca abriu um terminal.

### Corrigido
- O instalador do Windows não abria. O PowerShell que vem no Windows lia os
  acentos do arquivo errado e parava antes da primeira linha.
- Os guias mandavam digitar `claude < PROMPT.md`, que o PowerShell não aceita.
  Agora, basta abrir o `claude` e pedir para ele ler o arquivo.
- Uma busca nova não troca mais as conversas de empresa. O CRM reconhece cada uma
  pelo endereço no Google Maps, pelo CNPJ, pelo telefone ou pelo nome. Antes,
  usava o número dela na lista, que mudava a cada busca.
- Quem já tinha conversa e não veio na busca nova continua no CRM.
- Duas abas abertas ao mesmo tempo não apagam mais as anotações uma da outra.
- No Chrome, a página aberta direto do computador às vezes aparecia sem nada do que
  estava guardado, e o que se anotava nela sumia ao recarregar. Agora o CRM espera
  o navegador terminar de abrir a página antes de ler.
- Abrir o CRM com o Supabase ligado não apaga mais o que só estava no navegador.
- Os programas aceitam as chaves novas do Supabase, `sb_publishable_` e
  `sb_secret_`. Antes, só as antigas funcionavam, e elas serão descontinuadas no
  começo de 2027.
- Rascunho de mensagem só entra na empresa para a qual foi escrito, e o que foi
  aprovado para uma campanha não vale para a seguinte.
- A proposta de valor e o que falta no site, vindos da pesquisa com IA, chegam à
  ficha da empresa.
- O tema claro é legível em todas as telas, e nada fica cortado entre 360 e
  1.920 pixels de largura.

## [1.4.1] - 2026-12-23

### Corrigido
- O topo do CRM mostra o `SEGMENTO` e a `CIDADE` do `.env`. Antes dizia sempre
  "Certificadoras > Belo Horizonte". Sem os dois, essa parte some.
- A descrição que aparece ao compartilhar o link do CRM segue os mesmos valores.
- O topo do CRM cabe na tela, do celular ao monitor largo. Antes, a busca e os
  botões podiam ficar para fora. Quando falta espaço, a busca encolhe primeiro
  e os números saem inteiros, sem corte no meio.

### Alterado
- Os guias pedem para preencher `SEGMENTO` e `CIDADE` antes de rodar.

## [1.4.0] - 2026-12-23

### Adicionado
- `extrator.py`, o script da Fase 01. Os guias mandavam rodar esse arquivo, mas
  ele não estava no projeto. Ele busca empresas na Places API (New) e grava os
  CSVs em `prospects/`, na pasta de trabalho.
- As consultas ficam na faixa de preço mais barata que inclui telefone.
  Avaliações e descrição, que custam mais, só entram com `--avaliacoes`.
- O guia avisa que os termos do Google limitam guardar esses dados.

### Corrigido
- Os guias trazem as cotas gratuitas e os preços atuais do Google e mostram como
  limitar o gasto. Antes prometiam US$ 200 de crédito por mês, que o Google
  encerrou em março de 2025.
- WhatsApp que nunca foi validado aparece como "não verificado" no CRM e no CSV
  exportado. Antes aparecia como "não ativo". Leads que uma versão anterior já
  salvou no Supabase mantêm o valor antigo até serem validados.
- Cidade e bairro são lidos do endereço em qualquer estado. Antes, uma empresa
  de outra cidade podia aparecer como de Belo Horizonte.
- `merge.py` não ignora mais buscas com a palavra "agente", como "agente de
  viagens". Quando nenhuma empresa passa no filtro, diz o que ajustar.

### Alterado
- `merge.py` junta os CSVs do dia mais recente sem precisar editar `DATE`. Para
  juntar vários dias, `DATE` aceita o começo da data, como `2026-12`.
- O estado alvo fica em `UF` e `DDDS`, no `merge.py`. Antes, trocar os DDDs não
  bastava, porque o endereço precisava ser de Minas Gerais.

## [1.3.3] - 2026-12-23

### Corrigido
- O topo do CRM, o título da aba e o nome do CSV exportado usam a `AGENCIA` do
  `.env`. Antes traziam, fixa, a marca da agência do autor. Sem `AGENCIA`, o
  topo mostra só "Prospecção".

### Alterado
- As etapas e notas guardadas no navegador passam para a chave `invictus_crm`.
  Quem já usa o CRM não perde nada: ele lê a chave antiga e não a apaga.
- O ícone da aba é neutro, e a licença e os créditos citam só o autor.

## [1.3.2] - 2026-12-23

### Corrigido
- O guia e o `PROMPT.md` avisam que o `index.html` leva todos os leads e que o
  endereço do Vercel abre para qualquer pessoa. Os dois mostram como exigir
  login antes de publicar. O README chamava esse endereço de privado.

## [1.3.1] - 2026-12-23

### Corrigido
- As fases 02 a 07 rodam em qualquer computador sem editar caminhos: os
  scripts leem e gravam os dados na pasta do projeto.
- `fase_d_wa_validar.py` consulta a Evolution API com o endereço, a chave e a
  instância do `.env`, sem acessar o servidor por SSH. Sem esses dados, avisa
  e não valida nenhum número.
- `fase_e_anuncia_real.py` lê o CSV da Fase 02, como o guia descreve. Antes
  pedia o `leads_final.json`, que só existe depois da Fase 08.
- `merge.py` diz onde procurou quando não encontra os CSVs.
- `fase_a_cnpj.py` não mostra mais um aviso de sintaxe no Python 3.12 ou mais
  novo.

### Adicionado
- `PASTA_TRABALHO`, opcional no `.env`, para guardar os dados da rodada em
  outra pasta.
- Teste automático das fases em uma pasta limpa, com empresas fictícias e
  serviços simulados.

### Alterado
- O guia publica no Vercel só o `index.html`, em uma pasta à parte. A pasta do
  projeto guarda também o `.env` com as chaves e os dados dos leads.

## [1.3.0] - 2026-12-08

### Adicionado
- Grok (xAI) como provedor opcional de rascunhos, com `--provider xai` ou `OUTREACH_PROVIDER=xai`.
- CRM de demonstração com seis empresas fictícias (`python build_html_v2.py --demo`).
- Resumo em inglês (`README.en.md`) e código de conduta.

### Alterado
- Adapters de OpenAI e xAI compartilham a mesma base; o padrão continua sendo OpenAI.

## [1.2.1] - 2026-09-17

### Corrigido
- Workflow legado de lint volta a ficar verde. A dívida anterior à v1.2 fica
  registrada por arquivo, enquanto o módulo novo permanece sem exceções.
- Assinatura do adapter ajustada para atender ao flake8 sem alterar o contrato.

## [1.2.0] - 2026-09-17

### Adicionado
- Bancada opcional de primeira abordagem assistida por IA.
- Três variantes por lead: direta, gancho real e diagnóstica.
- Saída estruturada pela Responses API e evidências rastreáveis por frase factual.
- Guardrails determinísticos para links, múltiplas perguntas, garantias, emojis,
  travessões, termos bloqueados, tamanho e evidências inexistentes.
- Aba Mensagens IA no CRM, com edição, aprovação humana, cópia e abertura manual
  do WhatsApp. Não existe envio automático.
- Regeneração incremental por hash de contexto e modo `--dry-run` sem chamada de API.
- Testes unitários e CI para Python e JavaScript do template.

### Segurança
- A chave OpenAI é usada apenas no script local e nunca é embutida no HTML.
- Arquivos de campanha, leads, rascunhos e HTML gerado permanecem ignorados pelo Git.
- README agora alerta explicitamente contra publicar dados reais sem controle de acesso.

## [1.1.0] - 2026-09-17

Esta versão transforma o acompanhamento pós-abordagem em um fluxo
operacional dentro do próprio CRM. A implementação passou mais tempo em
uso real antes de voltar ao template público, para que a cadência fosse
publicada com comportamento previsível e migração sem perda do histórico.

### Adicionado
- Cadência sugerida de sete dias, com follow-ups em D+1, D+3 e D+5.
- Agenda editável de próximo passo por lead.
- Badges de follow-up planejado, para hoje e atrasado.
- Filtro "Follow-ups do dia", incluindo pendências vencidas.
- Status "Sem resposta" após o terceiro follow-up.
- Motivo de perda estruturado no dossiê e na exportação CSV.
- Novos campos equivalentes no Supabase, com migração idempotente.

### Alterado
- O estado antigo do localStorage é normalizado automaticamente, sem apagar
  status, notas ou atividade existentes.
- O reset do pipeline também limpa agenda, cadência e motivo de perda.
- A exportação CSV agora inclui follow-ups, próximo passo e motivo de perda.

## [1.0.1] - 2026-04-24

Patch após o primeiro smoke test end-to-end com PostgREST.

### Corrigido
- `schema.sql`: adicionadas colunas `maps_avaliacoes` e `maps_fotos`
  (ausentes faziam o sync incremental falhar com HTTP 400 PGRST204).
- `fase_sync_supabase.py`: troca de `datetime.utcnow()` (deprecated em
  Python 3.12+) por `datetime.now(timezone.utc)`. Inclui agora os campos
  Maps adicionais no upsert de novos leads.
- `fase_sync_supabase.py`: `--dry-run` não modifica mais o
  `leads_final.json` local. Antes regravava o arquivo mesmo em
  simulação.
- `template_crm.html`: aba "Atividade" no dossiê não voltava para "Visão
  Geral" após adicionar uma nota. `renderDossierBody` agora respeita
  `activeTab` ao re-renderizar os panels.
- `setup_supabase.py`: instruções do modo manual não geram mais URL
  inválida quando o `SUPABASE_URL` não é supabase.com (instâncias
  self-hosted ou compatíveis).

### Adicionado
- `migrate_localstorage_to_supabase.py`: migra estado standalone
  (localStorage do CRM) para o Supabase, preservando status, notas e
  atividade entre versões.

## [1.0.0] - 2026-04-24

Primeira versão pública. Pipeline completo de prospecção B2B local com
Claude Code, modo incremental e CRM kanban.

### Adicionado
- Pipeline em nove fases: Google Places, dedup, scraping CNPJ, BrasilAPI,
  rapport humano via IA, validação WhatsApp, checagem Meta Ad Library,
  consolidação, CRM kanban estático.
- Modo incremental real via Supabase: a partir da segunda execução,
  apenas leads novos entram; status, notas e atividade dos antigos são
  preservados.
- Sync multi-device opcional: cada usuário cria o próprio projeto
  Supabase grátis, sem multi-tenancy nem servidor compartilhado.
- CRM com kanban de seis colunas, drag-drop, dossiê quatro abas, command
  palette (`Cmd+K`/`Ctrl+K`), filtros chips, export CSV, badges "Novo",
  histórico de execuções, indicador de sync no header e fallback
  localStorage para uso offline.
- Schema SQL completo com RLS, índices únicos por `(cnpj, agencia)` e
  `(whatsapp, agencia)`, trigger de `updated_at`, view de stats por
  status.
- Setup automatizado em três comandos (`git clone`, `./setup.sh`,
  `claude < PROMPT.md`) para macOS, Linux e Windows.
- Documentação completa: README, arquitetura, COMO_RODAR e PROMPT.

### Limitações conhecidas
- Google Ads Transparency Center: a API só verifica anunciantes
  políticos no Brasil. Anunciantes comerciais não aparecem como "ativo"
  pelo método público.
- Validação de WhatsApp depende da Evolution API (auto-hospedada).
  Sem ela, o pipeline registra apenas "provável" baseado no DDD.
- Playwright para Meta Ad Library exige Chromium instalado localmente.
