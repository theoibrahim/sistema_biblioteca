-- SCRIPT DE CRIAÇÃO DAS TABELAS DO BANCO DE DADOS (DDL) --

DROP TABLE IF EXISTS Multa CASCADE;
DROP TABLE IF EXISTS Emprestimo CASCADE;
DROP TABLE IF EXISTS Exemplar CASCADE;
DROP TABLE IF EXISTS Livro_Autor CASCADE;
DROP TABLE IF EXISTS Livro CASCADE;
DROP TABLE IF EXISTS Autor CASCADE;
DROP TABLE IF EXISTS Categoria CASCADE;
DROP TABLE IF EXISTS Usuario CASCADE;

-- TABELA CATEGORIA --
CREATE TABLE Categoria (
    id_categoria SERIAL PRIMARY KEY,
    nome VARCHAR(50) NOT NULL UNIQUE);

-- TABELA AUTOR --
CREATE TABLE Autor (
    id_autor SERIAL PRIMARY KEY,
    nome VARCHAR(150) NOT NULL
);

-- TABELA LIVRO --
CREATE TABLE Livro (
    id_livro SERIAL PRIMARY KEY,
    titulo VARCHAR(200) NOT NULL,
    edicao SMALLINT NOT NULL CHECK (edicao > 0),
    id_categoria INTEGER NOT NULL,
    CONSTRAINT fk_livro_categoria
        FOREIGN KEY (id_categoria) REFERENCES Categoria (id_categoria)
        ON UPDATE CASCADE ON DELETE RESTRICT
);

-- TABELA ASSOCIATIVA LIVRO_AUTOR (N:M) --
CREATE TABLE Livro_Autor (
    id_livro INTEGER NOT NULL,
    id_autor INTEGER NOT NULL,
    PRIMARY KEY (id_livro, id_autor),
    CONSTRAINT fk_livro_autor_livro
        FOREIGN KEY (id_livro) REFERENCES Livro (id_livro)
        ON UPDATE CASCADE ON DELETE CASCADE,
    CONSTRAINT fk_livro_autor_autor
        FOREIGN KEY (id_autor) REFERENCES Autor (id_autor)
        ON UPDATE CASCADE ON DELETE RESTRICT
);

-- TABELA EXEMPLAR --
CREATE TABLE Exemplar (
    id_exemplar SERIAL PRIMARY KEY,
    id_livro INTEGER NOT NULL,
    condicao VARCHAR(30) NOT NULL,
    status_exemplar VARCHAR(20) NOT NULL DEFAULT 'DISPONIVEL',
    CONSTRAINT fk_exemplar_livro
        FOREIGN KEY (id_livro) REFERENCES Livro (id_livro)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT ck_status_exemplar
        CHECK (status_exemplar IN ('DISPONIVEL', 'EMPRESTADO', 'INDISPONIVEL'))
);

-- TABELA USUARIO --
CREATE TABLE Usuario (
    id_usuario SERIAL PRIMARY KEY,
    nome VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    senha VARCHAR(255) NOT NULL,
    status_usuario VARCHAR(20) NOT NULL DEFAULT 'ATIVO',
    CONSTRAINT ck_status_usuario
        CHECK (status_usuario IN ('ATIVO', 'BLOQUEADO', 'INATIVO'))
);

-- TABELA EMPRESTIMO --
CREATE TABLE Emprestimo (
    id_emprestimo SERIAL PRIMARY KEY,
    id_exemplar INTEGER NOT NULL,
    id_usuario INTEGER NOT NULL,
    data_emprestimo DATE NOT NULL DEFAULT CURRENT_DATE,
    data_prazo DATE NOT NULL,
    data_devolucao DATE NULL,
    renovacoes SMALLINT NOT NULL DEFAULT 0,
    CONSTRAINT fk_emprestimo_exemplar
        FOREIGN KEY (id_exemplar) REFERENCES Exemplar (id_exemplar)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_emprestimo_usuario
        FOREIGN KEY (id_usuario) REFERENCES Usuario (id_usuario)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT ck_renovacoes
        CHECK (renovacoes BETWEEN 0 AND 2)
);

-- TABELA MULTA --
CREATE TABLE Multa (
    id_multa SERIAL PRIMARY KEY,
    id_emprestimo INTEGER NOT NULL UNIQUE,
    valor DECIMAL(10, 2) NOT NULL CHECK (valor > 0),
    data_geracao DATE NOT NULL DEFAULT CURRENT_DATE,
    data_pagamento DATE NULL,
    CONSTRAINT fk_multa_emprestimo
        FOREIGN KEY (id_emprestimo) REFERENCES Emprestimo (id_emprestimo)
        ON UPDATE CASCADE ON DELETE RESTRICT
);