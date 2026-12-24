# Ligar a nuvem (Supabase)

Opcional. Sem ela, o CRM guarda tudo no navegador e funciona por inteiro. Com ela, o computador e o celular veem as mesmas conversas, e cada busca nova acrescenta só as empresas que faltam.

O Supabase é um banco de dados na internet. Você cria o seu, no plano gratuito, e o autor deste projeto não tem acesso a ele.

> **Quem abre a página vê e muda tudo.** Com a nuvem ligada, o `index.html` leva a chave pública do seu banco, e essa chave lê e altera a tabela de empresas. Guarde o arquivo como guarda uma planilha de clientes e só publique atrás de login, como mostra o [passo 12 do guia](../COMO_RODAR.md#passo-12-publicar-na-vercel-opcional).

## 1. Criar o projeto

1. Entre em [supabase.com](https://supabase.com) e crie a sua conta.
2. Clique em **New project**.
3. Dê um nome, crie uma senha forte para o banco e guarde essa senha.
4. Em **Region**, escolha **South America (São Paulo)**. Confirme e espere uns dois minutos.

## 2. Copiar as chaves para o `.env`

| Linha do `.env` | Onde fica no Supabase |
|---|---|
| `SUPABASE_URL` | Botão **Connect**, no topo do projeto. É o endereço que termina em `.supabase.co` |
| `SUPABASE_ANON_KEY` | **Settings > API Keys**, a chave **publishable**. É a pública, que vai na página do CRM |
| `SUPABASE_SERVICE_ROLE_KEY` | **Settings > API Keys**, a chave **secret**. Só os programas usam, e ela nunca vai na página |

Preencha também a `AGENCIA`. Sem ela, a página fica com a nuvem desligada.

Quem já tinha as chaves antigas, `anon` e `service_role`, pode continuar com elas por enquanto. O Supabase [avisa](https://supabase.com/docs/guides/getting-started/api-keys) que elas serão descontinuadas no começo de 2027.

> **A chave secreta abre o banco inteiro.** Não mande para ninguém, não cole em conversa e não troque uma pela outra no `.env`.

## 3. Criar as tabelas

Na pasta do projeto, com o Python ligado como mostra o [guia](../COMO_RODAR.md):

```bash
python setup_supabase.py
```

Ele mostra um endereço. Abra, cole ali todo o conteúdo do arquivo `supabase/schema.sql` e clique em **Run**. Depois, rode o comando de novo: ele confere e diz que as duas tabelas respondem.

Rodar outra vez não apaga nada.

<details>
<summary><b>Fazer isso sem copiar e colar</b></summary>

Preencha `SUPABASE_DB_URL` no `.env`, e o programa cria as tabelas sozinho. O endereço está em **Connect**, na opção **Session pooler**, com a senha do banco no lugar de `[YOUR-PASSWORD]`. A conexão direta também serve, mas pede uma internet com IPv6, que nem toda operadora entrega.
</details>

## 4. Enviar as empresas e montar a página

```bash
python fase_sync_supabase.py
python build_html_v2.py
```

O primeiro envia a lista. O segundo monta o `index.html` já com a nuvem ligada. Se você já tinha conversas neste navegador, elas sobem sozinhas na primeira vez que a página abrir.

## Como fica o CRM

No topo, ao lado da busca, o CRM diz se está tudo guardado. Clicar ali sincroniza na hora.

| No topo | O que quer dizer |
|---|---|
| **Salvo na nuvem** | Tudo o que você fez já subiu |
| **2 mudanças por enviar** | Está guardado no navegador e sobe em seguida |
| **Sem conexão** | Continue trabalhando. O que mudar sobe quando a internet voltar |
| **3 fora da nuvem** | Essas empresas ainda não foram enviadas. Rode o `fase_sync_supabase.py` de novo |
| **Nuvem parada** | O Supabase recusou. Uma faixa na tela explica o motivo |

- Notas escritas em dois aparelhos ficam as duas.
- Se a etapa mudou nos dois antes de um saber do outro, fica a mais avançada. Uma faixa avisa, e você escolhe qual vale.
- A página aberta procura novidades a cada minuto.
- Aparecem os filtros **Não contactados** e **Da última busca** e, no menu ⋯, **Buscas já feitas**.

## Limites do plano gratuito

Conferido em dezembro de 2026, na [página de preços](https://supabase.com/pricing) do Supabase:

- 500 MB de banco e 5 GB de tráfego por mês, em até dois projetos ativos.
- **O projeto para depois de uma semana sem uso.** Entre no painel do Supabase para reativar. Enquanto isso, o CRM continua guardando no navegador.
- O plano pago começa em US$ 25 por mês.

## Para quem programa

O `schema.sql` cria:

- a tabela `leads`, com uma linha por empresa: dados públicos, etapa, notas, atividade, próximo passo e revisão dos rascunhos;
- a tabela `execucoes`, com o histórico das buscas;
- índices únicos por CNPJ e agência, e por WhatsApp e agência quando não há CNPJ, para não repetir empresa;
- um gatilho que atualiza o `updated_at`. É por ele que o CRM percebe que outro aparelho mexeu na linha;
- a visão `leads_stats`, com a contagem por etapa.

A segurança por linha (RLS) vem ligada com uma regra aberta, que serve para um projeto de uma pessoa só. O próprio arquivo tem, comentado, um exemplo de regra que exige login.
