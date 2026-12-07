import hashlib
import os
from datetime import date, timedelta
from decimal import Decimal
import psycopg2
from psycopg2.extras import RealDictCursor


def carregar_env(caminho_env=".env"):
    """Carrega variáveis de um arquivo .env caso exista na raiz do projeto."""
    if not os.path.exists(caminho_env):
        caminho_pai = os.path.join("..", caminho_env)
        if os.path.exists(caminho_pai):
            caminho_env = caminho_pai
        else:
            return

    with open(caminho_env, "r", encoding="utf-8") as arquivo:
        for linha in arquivo:
            linha = linha.strip()
            if not linha or linha.startswith("#") or "=" not in linha:
                continue
            chave, valor = linha.split("=", 1)
            os.environ.setdefault(chave.strip(), valor.strip())


def gerar_hash_senha(senha_plana: str) -> str:
    """RNF03: Gera hash SHA-256 hexadecimal da senha."""
    return hashlib.sha256(senha_plana.encode("utf-8")).hexdigest()


def conectar():
    """RNF01: Abre conexão com o banco PostgreSQL usando variáveis de ambiente."""
    carregar_env()
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "biblioteca_db"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", ""),
        cursor_factory=RealDictCursor,
    )


def sincronizar_status_atrasos(cur, id_usuario: int = None):
    """RN01/RN05: Bloqueia automaticamente usuários ATIVOS com empréstimos ativos em atraso."""
    if id_usuario is not None:
        cur.execute(
            """
            UPDATE Usuario
            SET status_usuario = 'BLOQUEADO'
            WHERE id_usuario = %s
              AND status_usuario = 'ATIVO'
              AND EXISTS (
                  SELECT 1
                  FROM Emprestimo
                  WHERE id_usuario = Usuario.id_usuario
                    AND data_devolucao IS NULL
                    AND data_prazo < CURRENT_DATE
              );
            """,
            (id_usuario,),
        )
    else:
        cur.execute(
            """
            UPDATE Usuario
            SET status_usuario = 'BLOQUEADO'
            WHERE status_usuario = 'ATIVO'
              AND EXISTS (
                  SELECT 1
                  FROM Emprestimo
                  WHERE id_usuario = Usuario.id_usuario
                    AND data_devolucao IS NULL
                    AND data_prazo < CURRENT_DATE
              );
            """
        )


# ----------------------------------------------------------------------------
# UC02 / RF06: AUTENTICAÇÃO E USUÁRIOS
# ----------------------------------------------------------------------------

def autenticar_usuario(email: str, senha: str):
    senha_hash = gerar_hash_senha(senha)
    sql = """
        SELECT id_usuario, nome, email, status_usuario
        FROM Usuario
        WHERE email = %s AND senha = %s;
    """
    with conectar() as conn, conn.cursor() as cur:
        cur.execute(sql, (email.strip().lower(), senha_hash))
        usuario = cur.fetchone()
        if not usuario:
            return None, "E-mail ou senha inválidos."
        if usuario["status_usuario"] == "INATIVO":
            return None, "Cadastro INATIVO. Procure o balcão da biblioteca."

        # Atualiza para BLOQUEADO caso possua empréstimo em atraso
        sincronizar_status_atrasos(cur, usuario["id_usuario"])
        if cur.rowcount > 0:
            usuario["status_usuario"] = "BLOQUEADO"
        conn.commit()

        usuario["perfil"] = (
            "BIBLIOTECARIO"
            if usuario["email"].endswith("@biblioteca.br")
            else "USUARIO"
        )
        return usuario, "Autenticação realizada com sucesso."


def cadastrar_usuario(nome: str, email: str, senha: str, status_usuario: str = "ATIVO"):
    senha_hash = gerar_hash_senha(senha)
    sql = """
        INSERT INTO Usuario (nome, email, senha, status_usuario)
        VALUES (%s, %s, %s, %s)
        RETURNING id_usuario;
    """
    with conectar() as conn, conn.cursor() as cur:
        cur.execute(sql, (nome.strip(), email.strip().lower(), senha_hash, status_usuario))
        novo_id = cur.fetchone()["id_usuario"]
        conn.commit()
        return novo_id


def listar_usuarios():
    with conectar() as conn, conn.cursor() as cur:
        sincronizar_status_atrasos(cur)
        conn.commit()
        cur.execute(
            """
            SELECT id_usuario, nome, email, status_usuario
            FROM Usuario
            ORDER BY id_usuario;
            """
        )
        return cur.fetchall()


def atualizar_usuario(id_usuario: int, nome: str, email: str, status_usuario: str):
    sql = """
        UPDATE Usuario
        SET nome = %s, email = %s, status_usuario = %s
        WHERE id_usuario = %s;
    """
    with conectar() as conn, conn.cursor() as cur:
        cur.execute(sql, (nome.strip(), email.strip().lower(), status_usuario, id_usuario))
        atualizados = cur.rowcount
        conn.commit()
        return atualizados > 0


# ----------------------------------------------------------------------------
# UC01 / UC10 / RF01 a RF05: ACERVO (CATEGORIA, AUTOR, LIVRO, EXEMPLAR)
# ----------------------------------------------------------------------------

def consultar_acervo(filtro_tipo: str = "TODOS", termo: str = ""):
    termo_like = f"%{termo.strip()}%"
    where_clause = ""
    params = []

    if filtro_tipo == "TITULO":
        where_clause = "WHERE l.titulo ILIKE %s"
        params.append(termo_like)
    elif filtro_tipo == "AUTOR":
        where_clause = """
            WHERE l.id_livro IN (
                SELECT la2.id_livro
                FROM Livro_Autor la2
                JOIN Autor a2 ON a2.id_autor = la2.id_autor
                WHERE a2.nome ILIKE %s
            )
        """
        params.append(termo_like)
    elif filtro_tipo == "CATEGORIA":
        where_clause = "WHERE c.nome ILIKE %s"
        params.append(termo_like)

    sql = f"""
        SELECT
            l.id_livro,
            l.titulo,
            l.edicao,
            c.nome AS categoria,
            COALESCE(STRING_AGG(DISTINCT a.nome, ', '), 'Sem autor') AS autores,
            COUNT(DISTINCT e.id_exemplar) FILTER (WHERE e.status_exemplar = 'DISPONIVEL') AS disponiveis,
            COUNT(DISTINCT e.id_exemplar) AS total_exemplares
        FROM Livro l
        JOIN Categoria c ON c.id_categoria = l.id_categoria
        LEFT JOIN Livro_Autor la ON la.id_livro = l.id_livro
        LEFT JOIN Autor a ON a.id_autor = la.id_autor
        LEFT JOIN Exemplar e ON e.id_livro = l.id_livro
        {where_clause}
        GROUP BY l.id_livro, l.titulo, l.edicao, c.nome
        ORDER BY l.id_livro;
    """
    with conectar() as conn, conn.cursor() as cur:
        cur.execute(sql, tuple(params))
        return cur.fetchall()


# Categorias (RF01)
def listar_categorias():
    with conectar() as conn, conn.cursor() as cur:
        cur.execute("SELECT id_categoria, nome FROM Categoria ORDER BY id_categoria;")
        return cur.fetchall()


def cadastrar_categoria(nome: str):
    with conectar() as conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO Categoria (nome) VALUES (%s) RETURNING id_categoria;",
            (nome.strip(),),
        )
        novo_id = cur.fetchone()["id_categoria"]
        conn.commit()
        return novo_id


def atualizar_categoria(id_categoria: int, novo_nome: str):
    with conectar() as conn, conn.cursor() as cur:
        cur.execute(
            "UPDATE Categoria SET nome = %s WHERE id_categoria = %s;",
            (novo_nome.strip(), id_categoria),
        )
        ok = cur.rowcount > 0
        conn.commit()
        return ok


def remover_categoria(id_categoria: int):
    with conectar() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM Categoria WHERE id_categoria = %s;", (id_categoria,))
        ok = cur.rowcount > 0
        conn.commit()
        return ok


# Autores (RF02)
def listar_autores():
    with conectar() as conn, conn.cursor() as cur:
        cur.execute("SELECT id_autor, nome FROM Autor ORDER BY id_autor;")
        return cur.fetchall()


def cadastrar_autor(nome: str):
    with conectar() as conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO Autor (nome) VALUES (%s) RETURNING id_autor;",
            (nome.strip(),),
        )
        novo_id = cur.fetchone()["id_autor"]
        conn.commit()
        return novo_id


def atualizar_autor(id_autor: int, novo_nome: str):
    with conectar() as conn, conn.cursor() as cur:
        cur.execute(
            "UPDATE Autor SET nome = %s WHERE id_autor = %s;",
            (novo_nome.strip(), id_autor),
        )
        ok = cur.rowcount > 0
        conn.commit()
        return ok


# Livros (RF03)
def cadastrar_livro(titulo: str, edicao: int, id_categoria: int, ids_autores: list[int]):
    if not ids_autores:
        raise ValueError("É obrigatório informar ao menos um autor para o livro.")
    with conectar() as conn, conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO Livro (titulo, edicao, id_categoria)
            VALUES (%s, %s, %s)
            RETURNING id_livro;
            """,
            (titulo.strip(), edicao, id_categoria),
        )
        id_livro = cur.fetchone()["id_livro"]
        for id_autor in set(ids_autores):
            cur.execute(
                "INSERT INTO Livro_Autor (id_livro, id_autor) VALUES (%s, %s);",
                (id_livro, id_autor),
            )
        conn.commit()
        return id_livro


def atualizar_livro(id_livro: int, titulo: str, edicao: int, id_categoria: int):
    with conectar() as conn, conn.cursor() as cur:
        cur.execute(
            """
            UPDATE Livro
            SET titulo = %s, edicao = %s, id_categoria = %s
            WHERE id_livro = %s;
            """,
            (titulo.strip(), edicao, id_categoria, id_livro),
        )
        ok = cur.rowcount > 0
        conn.commit()
        return ok


# Exemplares (RF04)
def listar_exemplares(apenas_disponiveis: bool = False):
    filtro = "WHERE e.status_exemplar = 'DISPONIVEL'" if apenas_disponiveis else ""
    sql = f"""
        SELECT e.id_exemplar, e.id_livro, l.titulo, l.edicao, e.condicao, e.status_exemplar
        FROM Exemplar e
        JOIN Livro l ON l.id_livro = e.id_livro
        {filtro}
        ORDER BY e.id_exemplar;
    """
    with conectar() as conn, conn.cursor() as cur:
        cur.execute(sql)
        return cur.fetchall()


def cadastrar_exemplar(id_livro: int, condicao: str, status_exemplar: str = "DISPONIVEL"):
    with conectar() as conn, conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO Exemplar (id_livro, condicao, status_exemplar)
            VALUES (%s, %s, %s)
            RETURNING id_exemplar;
            """,
            (id_livro, condicao.strip().upper(), status_exemplar.strip().upper()),
        )
        novo_id = cur.fetchone()["id_exemplar"]
        conn.commit()
        return novo_id


def atualizar_exemplar(id_exemplar: int, condicao: str, status_exemplar: str):
    with conectar() as conn, conn.cursor() as cur:
        cur.execute(
            """
            UPDATE Exemplar
            SET condicao = %s, status_exemplar = %s
            WHERE id_exemplar = %s;
            """,
            (condicao.strip().upper(), status_exemplar.strip().upper(), id_exemplar),
        )
        ok = cur.rowcount > 0
        conn.commit()
        return ok


# ----------------------------------------------------------------------------
# UC03 a UC09 / RF07 a RF10: CIRCULAÇÃO, VALIDAÇÕES (RN01 a RN06) E MULTAS
# ----------------------------------------------------------------------------

def validar_elegibilidade_usuario(cur, id_usuario: int):
    """RN01: Usuário deve estar ATIVO, sem empréstimos em atraso e sem multas pendentes."""
    sincronizar_status_atrasos(cur, id_usuario)

    cur.execute(
        "SELECT id_usuario, nome, status_usuario FROM Usuario WHERE id_usuario = %s;",
        (id_usuario,),
    )
    usuario = cur.fetchone()
    if not usuario:
        return False, "Usuário não encontrado."

    cur.execute(
        """
        SELECT COUNT(*) AS qtd_atrasados
        FROM Emprestimo
        WHERE id_usuario = %s
          AND data_devolucao IS NULL
          AND data_prazo < CURRENT_DATE;
        """,
        (id_usuario,),
    )
    qtd_atrasados = cur.fetchone()["qtd_atrasados"]
    if qtd_atrasados > 0:
        return False, (
            f"Operação negada (RN01): usuário possui {qtd_atrasados} empréstimo(s) "
            f"em atraso (status atualizado para '{usuario['status_usuario']}')."
        )

    if usuario["status_usuario"] != "ATIVO":
        return False, f"Operação negada (RN01): status do usuário é '{usuario['status_usuario']}'."

    cur.execute(
        """
        SELECT COUNT(*) AS qtd_multas
        FROM Multa m
        JOIN Emprestimo e ON e.id_emprestimo = m.id_emprestimo
        WHERE e.id_usuario = %s AND m.data_pagamento IS NULL;
        """,
        (id_usuario,),
    )
    if cur.fetchone()["qtd_multas"] > 0:
        return False, "Operação negada (RN01): usuário possui multa(s) em aberto."

    return True, "OK"


def registrar_emprestimo(id_usuario: int, id_exemplar: int):
    """UC06 / RF07: Aplica UC05 (RN01, RN02, RN03, RN04) em transação ACID."""
    with conectar() as conn:
        try:
            with conn.cursor() as cur:
                # RN01: Elegibilidade do usuário (e bloqueio automático se houver atraso)
                elegivel, msg = validar_elegibilidade_usuario(cur, id_usuario)
                if not elegivel:
                    conn.commit()
                    return False, msg

                # RN03: Limite de 3 empréstimos simultâneos
                cur.execute(
                    """
                    SELECT COUNT(*) AS ativos
                    FROM Emprestimo
                    WHERE id_usuario = %s AND data_devolucao IS NULL;
                    """,
                    (id_usuario,),
                )
                if cur.fetchone()["ativos"] >= 3:
                    conn.rollback()
                    return False, "Operação negada (RN03): limite máximo de 3 empréstimos simultâneos atingido."

                # RN02: Disponibilidade do exemplar (bloqueia linha na transação)
                cur.execute(
                    """
                    SELECT id_exemplar, status_exemplar
                    FROM Exemplar
                    WHERE id_exemplar = %s
                    FOR UPDATE;
                    """,
                    (id_exemplar,),
                )
                exemplar = cur.fetchone()
                if not exemplar:
                    conn.rollback()
                    return False, "Exemplar não encontrado."
                if exemplar["status_exemplar"] != "DISPONIVEL":
                    conn.rollback()
                    return False, f"Operação negada (RN02): exemplar está '{exemplar['status_exemplar']}'."

                # RN04: Prazo padrão de 7 dias corridos
                hoje = date.today()
                prazo = hoje + timedelta(days=7)

                cur.execute(
                    """
                    INSERT INTO Emprestimo (id_exemplar, id_usuario, data_emprestimo, data_prazo, renovacoes)
                    VALUES (%s, %s, %s, %s, 0)
                    RETURNING id_emprestimo;
                    """,
                    (id_exemplar, id_usuario, hoje, prazo),
                )
                id_emp = cur.fetchone()["id_emprestimo"]

                cur.execute(
                    "UPDATE Exemplar SET status_exemplar = 'EMPRESTADO' WHERE id_exemplar = %s;",
                    (id_exemplar,),
                )
            conn.commit()
            return True, f"Empréstimo #{id_emp} registrado com sucesso! Prazo de devolução: {prazo.strftime('%d/%m/%Y')}."
        except Exception as exc:
            conn.rollback()
            return False, f"Erro ao registrar empréstimo: {exc}"


def renovar_emprestimo(id_emprestimo: int, id_usuario_solicitante: int = None):
    """UC04 / RF08: Aplica UC05 (RN01 e RN04) em transação ACID."""
    with conectar() as conn:
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id_emprestimo, id_usuario, data_prazo, data_devolucao, renovacoes
                    FROM Emprestimo
                    WHERE id_emprestimo = %s
                    FOR UPDATE;
                    """,
                    (id_emprestimo,),
                )
                emp = cur.fetchone()
                if not emp:
                    conn.rollback()
                    return False, "Empréstimo não encontrado."

                if id_usuario_solicitante is not None and emp["id_usuario"] != id_usuario_solicitante:
                    conn.rollback()
                    return False, "Acesso negado: este empréstimo pertence a outro usuário."

                if emp["data_devolucao"] is not None:
                    conn.rollback()
                    return False, "Operação negada: este empréstimo já foi encerrado."

                # RN01: Usuário ativo, sem empréstimos atrasados e sem multas
                elegivel, msg = validar_elegibilidade_usuario(cur, emp["id_usuario"])
                if not elegivel:
                    conn.commit()
                    return False, msg

                # RN04: Máximo 2 renovações e não pode estar atrasado
                if emp["renovacoes"] >= 2:
                    conn.rollback()
                    return False, "Operação negada (RN04): limite máximo de 2 renovações já atingido."

                if date.today() > emp["data_prazo"]:
                    conn.rollback()
                    return False, "Operação negada (RN04): empréstimo em atraso não pode ser renovado."

                novo_prazo = emp["data_prazo"] + timedelta(days=7)
                novas_renovacoes = emp["renovacoes"] + 1

                cur.execute(
                    """
                    UPDATE Emprestimo
                    SET data_prazo = %s, renovacoes = %s
                    WHERE id_emprestimo = %s;
                    """,
                    (novo_prazo, novas_renovacoes, id_emprestimo),
                )
            conn.commit()
            return True, (
                f"Empréstimo #{id_emprestimo} renovado ({novas_renovacoes}/2)! "
                f"Novo prazo: {novo_prazo.strftime('%d/%m/%Y')}."
            )
        except Exception as exc:
            conn.rollback()
            return False, f"Erro ao renovar empréstimo: {exc}"


def registrar_devolucao(id_emprestimo: int):
    """UC07 / UC08 / RF09 / RF10: Devolve exemplar e aplica RN05 (multa + bloqueio) se atrasado."""
    with conectar() as conn:
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id_emprestimo, id_exemplar, id_usuario, data_prazo, data_devolucao
                    FROM Emprestimo
                    WHERE id_emprestimo = %s
                    FOR UPDATE;
                    """,
                    (id_emprestimo,),
                )
                emp = cur.fetchone()
                if not emp:
                    conn.rollback()
                    return False, "Empréstimo não encontrado."
                if emp["data_devolucao"] is not None:
                    conn.rollback()
                    return False, "Este empréstimo já teve devolução registrada."

                hoje = date.today()

                cur.execute(
                    "UPDATE Emprestimo SET data_devolucao = %s WHERE id_emprestimo = %s;",
                    (hoje, id_emprestimo),
                )
                cur.execute(
                    "UPDATE Exemplar SET status_exemplar = 'DISPONIVEL' WHERE id_exemplar = %s;",
                    (emp["id_exemplar"],),
                )

                # RN05: Verifica atraso
                if hoje > emp["data_prazo"]:
                    dias_atraso = (hoje - emp["data_prazo"]).days
                    valor_multa = Decimal(dias_atraso) * Decimal("2.00")

                    cur.execute(
                        """
                        INSERT INTO Multa (id_emprestimo, valor, data_geracao)
                        VALUES (%s, %s, %s)
                        RETURNING id_multa;
                        """,
                        (id_emprestimo, valor_multa, hoje),
                    )
                    id_multa = cur.fetchone()["id_multa"]

                    cur.execute(
                        "UPDATE Usuario SET status_usuario = 'BLOQUEADO' WHERE id_usuario = %s;",
                        (emp["id_usuario"],),
                    )
                    conn.commit()
                    return True, (
                        f"Devolução registrada com ATRASO de {dias_atraso} dia(s) (RN05). "
                        f"Multa #{id_multa} gerada no valor de R$ {valor_multa:.2f} e usuário BLOQUEADO."
                    )

                # Garante bloqueio caso o usuário ainda possua outro empréstimo vencido
                sincronizar_status_atrasos(cur, emp["id_usuario"])

            conn.commit()
            return True, "Devolução registrada dentro do prazo! Exemplar novamente DISPONIVEL."
        except Exception as exc:
            conn.rollback()
            return False, f"Erro ao registrar devolução: {exc}"


def registrar_pagamento_multa(id_multa: int):
    """UC09 / RF10: Quita multa e aplica RN06 (desbloqueia somente sem multas nem atrasos)."""
    with conectar() as conn:
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT m.id_multa, m.valor, m.data_pagamento, e.id_usuario
                    FROM Multa m
                    JOIN Emprestimo e ON e.id_emprestimo = m.id_emprestimo
                    WHERE m.id_multa = %s
                    FOR UPDATE;
                    """,
                    (id_multa,),
                )
                multa = cur.fetchone()
                if not multa:
                    conn.rollback()
                    return False, "Multa não encontrada."
                if multa["data_pagamento"] is not None:
                    conn.rollback()
                    return False, "Esta multa já foi quitada anteriormente."

                hoje = date.today()
                cur.execute(
                    "UPDATE Multa SET data_pagamento = %s WHERE id_multa = %s;",
                    (hoje, id_multa),
                )

                # RN06: Verifica se restam outras multas pendentes ou empréstimos em atraso
                cur.execute(
                    """
                    SELECT COUNT(*) AS pendentes
                    FROM Multa m
                    JOIN Emprestimo e ON e.id_emprestimo = m.id_emprestimo
                    WHERE e.id_usuario = %s AND m.data_pagamento IS NULL;
                    """,
                    (multa["id_usuario"],),
                )
                pendentes = cur.fetchone()["pendentes"]

                cur.execute(
                    """
                    SELECT COUNT(*) AS atrasados
                    FROM Emprestimo
                    WHERE id_usuario = %s
                      AND data_devolucao IS NULL
                      AND data_prazo < CURRENT_DATE;
                    """,
                    (multa["id_usuario"],),
                )
                atrasados = cur.fetchone()["atrasados"]

                if pendentes == 0 and atrasados == 0:
                    cur.execute(
                        """
                        UPDATE Usuario
                        SET status_usuario = 'ATIVO'
                        WHERE id_usuario = %s AND status_usuario = 'BLOQUEADO';
                        """,
                        (multa["id_usuario"],),
                    )
                    msg_extra = " Usuário reativado para 'ATIVO' (RN06)."
                elif pendentes > 0 and atrasados > 0:
                    msg_extra = (
                        f" Usuário permanece 'BLOQUEADO' pois ainda possui {pendentes} multa(s) "
                        f"pendente(s) e {atrasados} empréstimo(s) em atraso."
                    )
                elif pendentes > 0:
                    msg_extra = f" Usuário permanece 'BLOQUEADO' pois ainda possui {pendentes} multa(s) pendente(s)."
                else:
                    msg_extra = f" Usuário permanece 'BLOQUEADO' pois possui {atrasados} empréstimo(s) em atraso (RN01/RN06)."

            conn.commit()
            return True, f"Pagamento da multa #{id_multa} (R$ {multa['valor']:.2f}) registrado.{msg_extra}"
        except Exception as exc:
            conn.rollback()
            return False, f"Erro ao registrar pagamento: {exc}"


def listar_emprestimos(id_usuario: int = None, apenas_ativos: bool = False):
    condicoes = []
    params = []
    if id_usuario is not None:
        condicoes.append("emp.id_usuario = %s")
        params.append(id_usuario)
    if apenas_ativos:
        condicoes.append("emp.data_devolucao IS NULL")

    where = f"WHERE {' AND '.join(condicoes)}" if condicoes else ""
    sql = f"""
        SELECT
            emp.id_emprestimo,
            u.id_usuario,
            u.nome AS usuario,
            l.titulo AS livro,
            emp.id_exemplar,
            emp.data_emprestimo,
            emp.data_prazo,
            emp.data_devolucao,
            emp.renovacoes
        FROM Emprestimo emp
        JOIN Usuario u ON u.id_usuario = emp.id_usuario
        JOIN Exemplar ex ON ex.id_exemplar = emp.id_exemplar
        JOIN Livro l ON l.id_livro = ex.id_livro
        {where}
        ORDER BY emp.data_devolucao NULLS FIRST, emp.id_emprestimo DESC;
    """
    with conectar() as conn, conn.cursor() as cur:
        cur.execute(sql, tuple(params))
        return cur.fetchall()


def listar_multas(id_usuario: int = None, apenas_pendentes: bool = False):
    condicoes = []
    params = []
    if id_usuario is not None:
        condicoes.append("emp.id_usuario = %s")
        params.append(id_usuario)
    if apenas_pendentes:
        condicoes.append("m.data_pagamento IS NULL")

    where = f"WHERE {' AND '.join(condicoes)}" if condicoes else ""
    sql = f"""
        SELECT
            m.id_multa,
            u.id_usuario,
            u.nome AS usuario,
            l.titulo AS livro,
            m.valor,
            m.data_geracao,
            m.data_pagamento
        FROM Multa m
        JOIN Emprestimo emp ON emp.id_emprestimo = m.id_emprestimo
        JOIN Usuario u ON u.id_usuario = emp.id_usuario
        JOIN Exemplar ex ON ex.id_exemplar = emp.id_exemplar
        JOIN Livro l ON l.id_livro = ex.id_livro
        {where}
        ORDER BY m.data_pagamento NULLS FIRST, m.id_multa DESC;
    """
    with conectar() as conn, conn.cursor() as cur:
        cur.execute(sql, tuple(params))
        return cur.fetchall()