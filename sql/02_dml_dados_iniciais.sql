-- SCRIPT DE POPULAÇÃO DAS TABELAS COM DADOS INICIAIS DE TESTE (DML) --

INSERT INTO Categoria (nome) VALUES
    ('Literatura Estrangeira'),
    ('Engenharia'),
    ('Literatura Brasileira'),
    ('Matemática');

INSERT INTO Autor (nome) VALUES
    ('Aluísio Azevedo'),
    ('Ferdinand Pierre Beer'),
    ('E. Russell Johnston Jr.'),
    ('Robert L. Norton'),
    ('Fiódor Dostoiévski'),
    ('Machado de Assis'),
    ('James Stewart');

INSERT INTO Livro (titulo, edicao, id_categoria) VALUES
    ('O Cortiço', 30, 3),
    ('Mecânica dos Materiais', 8, 2),
    ('Cinemática e Dinâmica dos Mecanismos', 1, 2),
    ('Projeto de Máquinas', 4, 2),
    ('Crime e Castigo', 7, 1),
    ('Dom Casmurro', 12, 3),
    ('Cálculo - Volume 1', 8, 4);

INSERT INTO Livro_Autor (id_livro, id_autor) VALUES
    (1, 1), -- O Cortiço -> Aluísio Azevedo
    (2, 2), -- Mecânica dos Materiais -> Ferdinand Pierre Beer
    (2, 3), -- Mecânica dos Materiais -> E. Russell Johnston Jr.
    (3, 4), -- Cinemática e Dinâmica dos Mecanismos -> Robert L. Norton
    (4, 4), -- Projeto de Máquinas -> Robert L. Norton
    (5, 5), -- Crime e Castigo -> Fiódor Dostoiévski
    (6, 6), -- Dom Casmurro -> Machado de Assis
    (7, 7); -- Cálculo - Volume 1 -> James Stewart

INSERT INTO Exemplar (id_livro, condicao, status_exemplar) VALUES
    (1, 'NOVO', 'DISPONIVEL'),       -- id_exemplar = 1
    (1, 'BOM', 'EMPRESTADO'),        -- id_exemplar = 2 (emprestado para Bruno)
    (2, 'BOM', 'DISPONIVEL'),        -- id_exemplar = 3
    (3, 'NOVO', 'EMPRESTADO'),       -- id_exemplar = 4 (emprestado em atraso para José)
    (4, 'DESGASTADO', 'DISPONIVEL'), -- id_exemplar = 5
    (5, 'BOM', 'DISPONIVEL'),        -- id_exemplar = 6
    (5, 'DESGASTADO', 'DISPONIVEL'), -- id_exemplar = 7
    (6, 'BOM', 'DISPONIVEL'),        -- id_exemplar = 8
    (7, 'NOVO', 'DISPONIVEL');       -- id_exemplar = 9

-- Usuários: e-mails terminados em @biblioteca.br acessam como Bibliotecário;
-- demais e-mails acessam como Usuário (Leitor).

INSERT INTO Usuario (nome, email, senha, status_usuario) VALUES
    ('Bibliotecário Administrador', 'admin@biblioteca.br', '8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92', 'ATIVO'),
    ('Bruno Gomes', 'bruno@ufscar.br', '8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92', 'ATIVO'),
    ('José Augusto', 'jose@ufscar.br', '8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92', 'BLOQUEADO'),
    ('Theo Ibrahim', 'theo@ufscar.br', '8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92', 'BLOQUEADO');

-- Senha padrão de todos os usuários de teste: 123456
-- Hash SHA-256: 8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92

-- Empréstimos de demonstração:

-- 1. Empréstimo ativo dentro do prazo (pronto para testar renovação)
INSERT INTO Emprestimo (id_exemplar, id_usuario, data_emprestimo, data_prazo, data_devolucao, renovacoes) VALUES
    (2, 2, CURRENT_DATE - INTERVAL '2 days', CURRENT_DATE + INTERVAL '5 days', NULL, 0);

-- 2. Empréstimo ativo atrasado há 4 dias (pronto para testar devolução com geração de multa R$ 8,00)
INSERT INTO Emprestimo (id_exemplar, id_usuario, data_emprestimo, data_prazo, data_devolucao, renovacoes) VALUES
    (4, 3, CURRENT_DATE - INTERVAL '11 days', CURRENT_DATE - INTERVAL '4 days', NULL, 1);

-- 3. Empréstimo já devolvido com atraso que gerou multa pendente para Theo (id_usuario = 4)
INSERT INTO Emprestimo (id_exemplar, id_usuario, data_emprestimo, data_prazo, data_devolucao, renovacoes) VALUES
    (5, 4, CURRENT_DATE - INTERVAL '15 days', CURRENT_DATE - INTERVAL '8 days', CURRENT_DATE - INTERVAL '5 days', 0);

INSERT INTO Multa (id_emprestimo, valor, data_geracao, data_pagamento) VALUES
    (3, 6.00, CURRENT_DATE - INTERVAL '5 days', NULL);