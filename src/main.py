from datetime import date
import getpass
import psycopg2
import db


def ler_inteiro(mensagem: str) -> int:
    while True:
        try:
            return int(input(mensagem).strip())
        except ValueError:
            print("[!] Entrada inválida. Digite um número inteiro.")


def pausar():
    input("\nPressione ENTER para continuar...")


# ----------------------------------------------------------------------------
# TELAS COMPARTILHADAS (UC01 e UC04)
# ----------------------------------------------------------------------------

def tela_consultar_acervo():
    print("\n--- CONSULTA AO ACERVO (UC01) ---")
    print("1 - Listar todo o acervo")
    print("2 - Buscar por Título")
    print("3 - Buscar por Autor")
    print("4 - Buscar por Categoria")
    opcao = input("Escolha uma opção: ").strip()

    mapa = {"1": "TODOS", "2": "TITULO", "3": "AUTOR", "4": "CATEGORIA"}
    tipo = mapa.get(opcao, "TODOS")
    termo = ""
    if tipo != "TODOS":
        termo = input("Digite o termo de busca: ")

    livros = db.consultar_acervo(tipo, termo)
    if not livros:
        print("\nNenhum livro encontrado para os critérios informados.")
        return

    print("\n" + "=" * 95)
    print(f"{'ID':<4} | {'TÍTULO':<32} | {'ED.':<3} | {'CATEGORIA':<18} | {'AUTORES':<22} | {'DISP.'}")
    print("-" * 95)
    for l in livros:
        print(
            f"{l['id_livro']:<4} | {l['titulo'][:32]:<32} | {l['edicao']:<3} | "
            f"{l['categoria'][:18]:<18} | {l['autores'][:22]:<22} | "
            f"{l['disponiveis']}/{l['total_exemplares']}"
        )
    print("=" * 95)


def tela_minhas_pendencias(usuario):
    print(f"\n--- MEUS EMPRÉSTIMOS E MULTAS ({usuario['nome']}) ---")
    emprestimos = db.listar_emprestimos(id_usuario=usuario["id_usuario"])
    print("\n[Empréstimos]")
    if not emprestimos:
        print("Nenhum empréstimo registrado.")
    else:
        for e in emprestimos:
            if e["data_devolucao"]:
                status = f"Devolvido em {e['data_devolucao'].strftime('%d/%m/%Y')}"
            elif e["data_prazo"] < date.today():
                status = f"ATRASADO (Prazo vencido em {e['data_prazo'].strftime('%d/%m/%Y')})"
            else:
                status = f"ATIVO (Prazo: {e['data_prazo'].strftime('%d/%m/%Y')})"
            print(
                f"  #{e['id_emprestimo']} | Exemplar {e['id_exemplar']} - {e['livro']} | "
                f"Renovações: {e['renovacoes']}/2 | {status}"
            )

    multas = db.listar_multas(id_usuario=usuario["id_usuario"])
    print("\n[Multas]")
    if not multas:
        print("Nenhuma multa registrada.")
    else:
        for m in multas:
            status = (
                f"Paga em {m['data_pagamento'].strftime('%d/%m/%Y')}"
                if m["data_pagamento"]
                else "PENDENTE"
            )
            print(
                f"  Multa #{m['id_multa']} | {m['livro']} | "
                f"Valor: R$ {m['valor']:.2f} | Gerada em: {m['data_geracao'].strftime('%d/%m/%Y')} | {status}"
            )


def tela_renovar_emprestimo(usuario):
    print("\n--- RENOVAR EMPRÉSTIMO (UC04) ---")
    if usuario["perfil"] == "USUARIO":
        ativos = db.listar_emprestimos(id_usuario=usuario["id_usuario"], apenas_ativos=True)
    else:
        ativos = db.listar_emprestimos(apenas_ativos=True)

    if not ativos:
        print("Não há empréstimos ativos disponíveis para renovação.")
        return

    for e in ativos:
        print(
            f"  ID #{e['id_emprestimo']} | Usuário: {e['usuario']} | "
            f"Livro: {e['livro']} (Ex. {e['id_exemplar']}) | "
            f"Prazo: {e['data_prazo'].strftime('%d/%m/%Y')} | Renovações: {e['renovacoes']}/2"
        )

    id_emp = ler_inteiro("\nInforme o ID do empréstimo a renovar: ")
    id_solicitante = usuario["id_usuario"] if usuario["perfil"] == "USUARIO" else None
    _, msg = db.renovar_emprestimo(id_emp, id_solicitante)
    print(f"\n>> {msg}")


# ----------------------------------------------------------------------------
# TELAS EXCLUSIVAS DO BIBLIOTECÁRIO (UC06 a UC11)
# ----------------------------------------------------------------------------

def tela_registrar_emprestimo():
    print("\n--- REGISTRAR EMPRÉSTIMO (UC06) ---")
    print("Exemplares disponíveis no momento:")
    disponiveis = db.listar_exemplares(apenas_disponiveis=True)
    if not disponiveis:
        print("Nenhum exemplar disponível no acervo.")
        return

    for ex in disponiveis:
        print(f"  Exemplar #{ex['id_exemplar']} | {ex['titulo']} (Ed. {ex['edicao']}) | Condição: {ex['condicao']}")

    id_usuario = ler_inteiro("\nInforme o ID do Usuário: ")
    id_exemplar = ler_inteiro("Informe o ID do Exemplar: ")
    _, msg = db.registrar_emprestimo(id_usuario, id_exemplar)
    print(f"\n>> {msg}")


def tela_registrar_devolucao():
    print("\n--- REGISTRAR DEVOLUÇÃO (UC07 / UC08) ---")
    ativos = db.listar_emprestimos(apenas_ativos=True)
    if not ativos:
        print("Não há empréstimos ativos no momento.")
        return

    for e in ativos:
        print(
            f"  Empréstimo #{e['id_emprestimo']} | Usuário: {e['usuario']} | "
            f"Exemplar #{e['id_exemplar']} ({e['livro']}) | Prazo: {e['data_prazo'].strftime('%d/%m/%Y')}"
        )

    id_emp = ler_inteiro("\nInforme o ID do Empréstimo a devolver: ")
    _, msg = db.registrar_devolucao(id_emp)
    print(f"\n>> {msg}")


def tela_quitar_multa():
    print("\n--- REGISTRAR PAGAMENTO DE MULTA (UC09) ---")
    pendentes = db.listar_multas(apenas_pendentes=True)
    if not pendentes:
        print("Não há multas pendentes no sistema.")
        return

    for m in pendentes:
        print(
            f"  Multa #{m['id_multa']} | Usuário: {m['usuario']} (ID {m['id_usuario']}) | "
            f"Livro: {m['livro']} | Valor: R$ {m['valor']:.2f}"
        )

    id_multa = ler_inteiro("\nInforme o ID da Multa a quitar: ")
    _, msg = db.registrar_pagamento_multa(id_multa)
    print(f"\n>> {msg}")


def menu_gerenciar_acervo():
    while True:
        print("\n--- GERENCIAR ACERVO E EXEMPLARES (UC10) ---")
        print("1 - Categorias (Listar / Cadastrar / Editar / Remover)")
        print("2 - Autores (Listar / Cadastrar / Editar)")
        print("3 - Livros (Cadastrar / Editar)")
        print("4 - Exemplares (Listar / Cadastrar / Editar)")
        print("0 - Voltar")
        op = input("Opção: ").strip()

        try:
            if op == "1":
                for c in db.listar_categorias():
                    print(f"  #{c['id_categoria']} - {c['nome']}")
                sub = input("\n[C]adastrar, [E]ditar, [R]emover ou [Enter] para voltar: ").strip().upper()
                if sub == "C":
                    nome = input("Nome da categoria: ")
                    novo_id = db.cadastrar_categoria(nome)
                    print(f">> Categoria #{novo_id} cadastrada.")
                elif sub == "E":
                    idc = ler_inteiro("ID da categoria: ")
                    nome = input("Novo nome: ")
                    print(">> Atualizada." if db.atualizar_categoria(idc, nome) else ">> ID não encontrado.")
                elif sub == "R":
                    idc = ler_inteiro("ID da categoria a remover: ")
                    print(">> Removida." if db.remover_categoria(idc) else ">> ID não encontrado.")

            elif op == "2":
                for a in db.listar_autores():
                    print(f"  #{a['id_autor']} - {a['nome']}")
                sub = input("\n[C]adastrar, [E]ditar ou [Enter] para voltar: ").strip().upper()
                if sub == "C":
                    nome = input("Nome do autor: ")
                    novo_id = db.cadastrar_autor(nome)
                    print(f">> Autor #{novo_id} cadastrado.")
                elif sub == "E":
                    ida = ler_inteiro("ID do autor: ")
                    nome = input("Novo nome: ")
                    print(">> Atualizado." if db.atualizar_autor(ida, nome) else ">> ID não encontrado.")

            elif op == "3":
                sub = input("[C]adastrar novo livro ou [E]ditar existente: ").strip().upper()
                if sub == "C":
                    titulo = input("Título do livro: ")
                    edicao = ler_inteiro("Edição (número > 0): ")
                    print("Categorias disponíveis:")
                    for c in db.listar_categorias():
                        print(f"  #{c['id_categoria']} - {c['nome']}")
                    id_cat = ler_inteiro("ID da categoria: ")
                    print("Autores disponíveis:")
                    for a in db.listar_autores():
                        print(f"  #{a['id_autor']} - {a['nome']}")
                    raw_autores = input("IDs dos autores (separados por vírgula, ex: 1,2): ")
                    ids_autores = [int(x.strip()) for x in raw_autores.split(",") if x.strip()]
                    novo_id = db.cadastrar_livro(titulo, edicao, id_cat, ids_autores)
                    print(f">> Livro #{novo_id} cadastrado com sucesso.")
                elif sub == "E":
                    idl = ler_inteiro("ID do livro: ")
                    titulo = input("Novo título: ")
                    edicao = ler_inteiro("Nova edição: ")
                    id_cat = ler_inteiro("Novo ID da categoria: ")
                    print(">> Livro atualizado." if db.atualizar_livro(idl, titulo, edicao, id_cat) else ">> Não encontrado.")

            elif op == "4":
                for ex in db.listar_exemplares():
                    print(
                        f"  Exemplar #{ex['id_exemplar']} | Livro #{ex['id_livro']} ({ex['titulo']}) | "
                        f"Condição: {ex['condicao']} | Status: {ex['status_exemplar']}"
                    )
                sub = input("\n[C]adastrar exemplar, [E]ditar existente ou [Enter] para voltar: ").strip().upper()
                if sub == "C":
                    idl = ler_inteiro("ID do Livro: ")
                    cond = input("Condição física (NOVO, BOM, DESGASTADO): ")
                    novo_id = db.cadastrar_exemplar(idl, cond)
                    print(f">> Exemplar #{novo_id} cadastrado como DISPONIVEL.")
                elif sub == "E":
                    ide = ler_inteiro("ID do Exemplar: ")
                    cond = input("Nova condição (NOVO, BOM, DESGASTADO): ")
                    st = input("Novo status (DISPONIVEL, EMPRESTADO, INDISPONIVEL): ")
                    print(">> Exemplar atualizado." if db.atualizar_exemplar(ide, cond, st) else ">> Não encontrado.")

            elif op == "0":
                break
        except (psycopg2.Error, ValueError) as err:
            print(f"\n[!] Erro de integridade/validação: {err}")


def menu_gerenciar_usuarios():
    while True:
        print("\n--- GERENCIAR USUÁRIOS (UC11 / RF06) ---")
        for u in db.listar_usuarios():
            print(f"  #{u['id_usuario']} | {u['nome']} | {u['email']} | Status: {u['status_usuario']}")

        print("\n1 - Cadastrar novo usuário")
        print("2 - Atualizar usuário / Alterar status")
        print("0 - Voltar")
        op = input("Opção: ").strip()

        try:
            if op == "1":
                nome = input("Nome completo: ")
                email = input("E-mail (use @biblioteca.br para perfil Bibliotecário): ")
                senha = getpass.getpass("Senha: ")
                novo_id = db.cadastrar_usuario(nome, email, senha)
                print(f">> Usuário #{novo_id} cadastrado com sucesso.")
            elif op == "2":
                idu = ler_inteiro("ID do usuário: ")
                nome = input("Novo nome: ")
                email = input("Novo e-mail: ")
                status = input("Novo status (ATIVO, BLOQUEADO, INATIVO): ").strip().upper()
                print(">> Usuário atualizado." if db.atualizar_usuario(idu, nome, email, status) else ">> Não encontrado.")
            elif op == "0":
                break
        except psycopg2.Error as err:
            print(f"\n[!] Erro no banco de dados: {err}")


# ----------------------------------------------------------------------------
# MENUS PRINCIPAIS POR PERFIL
# ----------------------------------------------------------------------------

def loop_usuario(usuario):
    while True:
        print("\n" + "-" * 60)
        print(f"BIBLIOTECA - PERFIL LEITOR | {usuario['nome']} ({usuario['status_usuario']})")
        print("-" * 60)
        print("1 - Consultar Acervo (UC01)")
        print("2 - Consultar Meus Empréstimos e Multas (UC03)")
        print("3 - Renovar Empréstimo (UC04)")
        print("0 - Sair (Logout)")
        op = input("Escolha uma opção: ").strip()

        if op == "1":
            tela_consultar_acervo()
            pausar()
        elif op == "2":
            tela_minhas_pendencias(usuario)
            pausar()
        elif op == "3":
            tela_renovar_emprestimo(usuario)
            pausar()
        elif op == "0":
            break


def loop_bibliotecario(usuario):
    while True:
        print("\n" + "-" * 60)
        print(f"BIBLIOTECA - PERFIL BIBLIOTECÁRIO | {usuario['nome']}")
        print("-" * 60)
        print("1 - Consultar Acervo (UC01)")
        print("2 - Registrar Empréstimo (UC06)")
        print("3 - Renovar Empréstimo (UC04)")
        print("4 - Registrar Devolução (UC07 / UC08)")
        print("5 - Registrar Pagamento de Multa (UC09)")
        print("6 - Gerenciar Acervo e Exemplares (UC10)")
        print("7 - Gerenciar Usuários (UC11)")
        print("0 - Sair (Logout)")
        op = input("Escolha uma opção: ").strip()

        if op == "1":
            tela_consultar_acervo()
            pausar()
        elif op == "2":
            tela_registrar_emprestimo()
            pausar()
        elif op == "3":
            tela_renovar_emprestimo(usuario)
            pausar()
        elif op == "4":
            tela_registrar_devolucao()
            pausar()
        elif op == "5":
            tela_quitar_multa()
            pausar()
        elif op == "6":
            menu_gerenciar_acervo()
        elif op == "7":
            menu_gerenciar_usuarios()
        elif op == "0":
            break


# ----------------------------------------------------------------------------
# MENUS INICIAL
# ----------------------------------------------------------------------------

def main():
    while True:
        print("\n" + "-" * 60)
        print("SISTEMA DE GERENCIAMENTO DE BIBLIOTECA")
        print("-" * 60)
        print("1 - Realizar Login (UC02)")
        print("2 - Cadastrar Novo Leitor (RF06)")
        print("0 - Encerrar Sistema")
        op = input("Escolha uma opção: ").strip()

        if op == "1":
            email = input("E-mail: ")
            senha = getpass.getpass("Senha: ")
            try:
                usuario, msg = db.autenticar_usuario(email, senha)
                print(f"\n>> {msg}")
                if usuario:
                    if usuario["perfil"] == "BIBLIOTECARIO":
                        loop_bibliotecario(usuario)
                    else:
                        loop_usuario(usuario)
            except psycopg2.Error as err:
                print(f"\n[!] Falha de conexão com o PostgreSQL: {err}")
        elif op == "2":
            try:
                nome = input("Nome completo: ")
                email = input("E-mail institucional: ")
                senha = getpass.getpass("Crie uma senha: ")
                novo_id = db.cadastrar_usuario(nome, email, senha)
                print(f"\n>> Cadastro realizado com sucesso! Seu ID é #{novo_id}.")
            except psycopg2.Error as err:
                print(f"\n[!] Não foi possível cadastrar (e-mail já existente ou erro no banco): {err}")
        elif op == "0":
            print("Encerrando aplicação...")
            break


if __name__ == "__main__":
    main()