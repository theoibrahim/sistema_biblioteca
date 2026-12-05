# Sistema de Gerenciamento de Acervo e Circulação de Biblioteca

Sistema de informação desenvolvido para automatizar o controle de acervo bibliográfico e as operações de circulação de livros (empréstimos, renovações, devoluções e gestão de multas) de uma biblioteca pública, substituindo controles manuais em papel por uma aplicação integrada a um banco de dados relacional **PostgreSQL**.

* **Instituição:** Universidade Federal de São Carlos (UFSCar) — CCET / DEMec
* **Disciplina:** Tópicos em Banco de Dados e Engenharia de Software (2026)
* **Docente:** Prof. Dr. André de Freitas Smaira
* **Integrantes do Grupo:**
  * Bruno Vieira Gomes — RA: 802355
  * José Augusto Nascimento dos Santos — RA: 822647
  * Theo Ibrahim — RA: 800355

---

## 1. Ambiente de Desenvolvimento e Requisitos

O projeto foi desenvolvido, testado e validado no seguinte ambiente:

| Componente | Versão / Especificação Utilizada | Observações |
| :--- | :--- | :--- |
| **Sistema Operacional** | Windows 10 / Windows 11 (64 bits) | Compatível com ambientes Windows com PowerShell |
| **Linguagem (Python)** | Python 3.11+ (testado em 3.12) | Requer suporte a ambientes virtuais (`venv`) |
| **SGBD Relacional** | PostgreSQL 16 (compatível com 14+) | Serviço ativo localmente na porta padrão `5432` |
| **Driver PostgreSQL** | `psycopg2-binary >= 2.9.9` | Único pacote externo exigido (`requirements.txt`) |
| **Ferramentas Auxiliares** | DBeaver CE 24.x / VS Code / Git | Utilizadas na administração do BD e versionamento |

**Requisitos de Hardware e Software:** Não há exigência de hardware específico; basta uma máquina com Python 3.11+ e uma instância local (ou acessível em rede) do PostgreSQL em execução.

---

## 2. Estrutura do Repositório

```text
sistema_biblioteca/
├── sql/
│   ├── 01_ddl.sql                 # Criação das 8 tabelas, PKs, FKs e restrições
│   └── 02_dml_dados_iniciais.sql  # Dados iniciais de categorias, autores, livros, usuários e testes
├── src/
│   ├── db.py                      # Conexão PostgreSQL, transações ACID e regras de negócio (RN01-RN06)
│   └── main.py                    # Interface interativa de terminal (CLI) para Leitores e Bibliotecários
├── .env.example                   # Modelo de parâmetros de conexão com o banco (sem senhas reais)
├── .gitignore                     # Exclusão de arquivos locais sensíveis (.env, .venv/, dist/)
├── README.md                      # Documentação técnica e guia de reprodução do projeto
└── requirements.txt               # Lista de dependências Python do projeto
```

---

## 3. Instalação e Execução do Zero

Siga as etapas abaixo na ordem indicada para reproduzir o ambiente completo a partir de uma instalação limpa.

### Etapa 1: Clonar o Repositório

Abra o terminal (PowerShell ou Git Bash) e execute os comandos no diretório desejado:

```bash
git clone https://github.com/theoibrahim/sistema_biblioteca.git
cd sistema_biblioteca
```

### Etapa 2: Criar e Alimentar o Banco de Dados (Ordem dos Scripts)

Crie um banco de dados vazio chamado **`biblioteca_db`** no PostgreSQL e execute os scripts da pasta `sql/` **obrigatoriamente na seguinte ordem**:

1. **`sql/01_ddl.sql`** — Cria toda a estrutura relacional (`Categoria`, `Autor`, `Livro`, `Livro_Autor`, `Exemplar`, `Usuario`, `Emprestimo` e `Multa`) a partir do zero.
2. **`sql/02_dml_dados_iniciais.sql`** — Insere os registros iniciais de teste necessários para demonstrar empréstimos, renovações, atrasos e multas.

**Opção A — Via DBeaver (Interface Gráfica):**
1. Conecte-se ao servidor PostgreSQL (`localhost:5432`), clique com o botão direito em **Databases > Create New Database**, informe o nome `biblioteca_db` e clique em **OK**.
2. Abra um editor SQL conectado a `biblioteca_db` (**SQL Editor > New SQL Script**).
3. Cole o conteúdo de `sql/01_ddl.sql` e execute o script completo (`Alt + X`).
4. Em seguida, cole o conteúdo de `sql/02_dml_dados_iniciais.sql` e execute (`Alt + X`).

**Opção B — Via Terminal (`psql`):**
```bash
psql -U postgres -c "CREATE DATABASE biblioteca_db;"
psql -U postgres -d biblioteca_db -f sql/01_ddl.sql
psql -U postgres -d biblioteca_db -f sql/02_dml_dados_iniciais.sql
```

### Etapa 3: Configurar o Ambiente Virtual e Instalar Dependências

Na raiz da pasta `sistema_biblioteca`, crie e ative um ambiente virtual Python e instale o conector do PostgreSQL:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

> **Nota (Windows PowerShell):** Caso o Windows bloqueie a ativação do ambiente virtual, execute `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` e rode `.venv\Scripts\Activate.ps1` novamente.

### Etapa 4: Configurar os Parâmetros de Conexão (`.env`)

Crie uma cópia do arquivo `.env.example` na raiz do projeto com o nome **`.env`** e preencha com as credenciais da sua instância local do PostgreSQL:

```powershell
Copy-Item .env.example .env
```

Parâmetros configuráveis no arquivo `.env`:

| Parâmetro | Descrição | Valor Padrão |
| :--- | :--- | :--- |
| `DB_HOST` | Endereço do servidor PostgreSQL | `localhost` |
| `DB_PORT` | Porta de escuta do serviço PostgreSQL | `5432` |
| `DB_NAME` | Nome do banco de dados criado na Etapa 2 | `biblioteca_db` |
| `DB_USER` | Usuário administrador/proprietário do banco | `postgres` |
| `DB_PASSWORD` | Senha do usuário no PostgreSQL local | *(definida na instalação do SGBD)* |

### Etapa 5: Executar a Aplicação

Com o ambiente virtual ativo e o serviço do PostgreSQL em execução, inicie o sistema:

```powershell
python src/main.py
```

---

## 5. Roteiro de Testes e Demonstração

O script `02_dml_dados_iniciais.sql` cadastra previamente quatro usuários (todos com a senha padrão **`123456`**) e cenários prontos para validação imediata de todas as regras de negócio:

| Perfil de Acesso | E-mail de Login | Senha | Estado Inicial no Banco (Cenário de Teste) |
| :--- | :--- | :--- | :--- |
| **Bibliotecário** | `admin@biblioteca.br` | `123456` | Acesso completo: gestão de acervo/usuários, registro de empréstimos, devoluções e baixa de multas. |
| **Leitor (`ATIVO`)** | `bruno@ufscar.br` | `123456` | Possui o **Empréstimo #1** ativo dentro do prazo (permite testar consulta e renovação `UC04`). |
| **Leitor (`ATIVO`)** | `jose@ufscar.br` | `123456` | Possui o **Empréstimo #2** atrasado há 4 dias (ao devolver pelo Bibliotecário, gera multa de **R$ 8,00** e bloqueia o usuário conforme `RN05`). |
| **Leitor (`BLOQUEADO`)** | `theo@ufscar.br` | `123456` | Possui a **Multa #1** pendente no valor de **R$ 6,00** (impedido de pegar livros pela `RN01`; ao quitar pelo Bibliotecário, retorna a `ATIVO` pela `RN06`). |

### Sequência Sugerida para Validação Rápida
1. **Login como Leitor (`bruno@estudante.ufscar.br`):** Consultar o acervo (`Opção 1`), verificar empréstimos (`Opção 2`) e renovar o Empréstimo `#1` (`Opção 3`).
2. **Login como Bibliotecário (`admin@biblioteca.br`):**
   * Registrar um novo empréstimo (`Opção 2`) para o usuário `#2` (Bruno) utilizando um exemplar disponível (ex.: Exemplar `#1`).
   * Registrar a devolução (`Opção 4`) do Empréstimo `#2` (José) e observar a geração automática da multa por atraso e o bloqueio cadastral.
   * Registrar o pagamento (`Opção 5`) da Multa `#1` (Theo) e confirmar a reativação automática do usuário na listagem (`Opção 7`).