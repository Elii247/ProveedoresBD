-- ══════════════════════════════════════════════════
--  AGENDA JUDICIAL — Esquema de Base de Datos
-- ══════════════════════════════════════════════════

CREATE DATABASE IF NOT EXISTS agenda_judicial CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE agenda_judicial;

-- Aseguradoras
CREATE TABLE IF NOT EXISTS aseguradoras (
    id       INT AUTO_INCREMENT PRIMARY KEY,
    nombre   VARCHAR(100) NOT NULL UNIQUE,
    activo   BOOLEAN DEFAULT TRUE,
    creado   DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Juzgados
CREATE TABLE IF NOT EXISTS juzgados (
    id       INT AUTO_INCREMENT PRIMARY KEY,
    nombre   VARCHAR(150) NOT NULL UNIQUE,
    ciudad   VARCHAR(100),
    activo   BOOLEAN DEFAULT TRUE,
    creado   DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Usuarios del sistema
CREATE TABLE IF NOT EXISTS usuarios (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    username     VARCHAR(80)  NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    nombre       VARCHAR(150) NOT NULL,
    rol          ENUM('admin','usuario') DEFAULT 'usuario',
    activo       BOOLEAN DEFAULT TRUE,
    creado       DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Expedientes (casos)
CREATE TABLE IF NOT EXISTS expedientes (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    aseguradora_id INT NOT NULL,
    abogado        VARCHAR(150) NOT NULL,
    juzgado_id     INT NOT NULL,
    estado         ENUM('pendiente','en_curso','cerrado') DEFAULT 'pendiente',
    fecha_inicio   DATE,
    fecha_cierre   DATE,
    notas          TEXT,
    creado         DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (aseguradora_id) REFERENCES aseguradoras(id),
    FOREIGN KEY (juzgado_id)     REFERENCES juzgados(id)
);

-- Agenda (citas del día)
CREATE TABLE IF NOT EXISTS agenda (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    expediente_id  INT NOT NULL,
    fecha          DATE NOT NULL,
    hora           TIME,
    descripcion    TEXT,
    creado         DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (expediente_id) REFERENCES expedientes(id)
);

-- ── Datos de ejemplo ──────────────────────────────
INSERT INTO aseguradoras (nombre) VALUES
    ('ASSA'), ('ANCON'), ('CONANCE'), ('PARTICULAR'), ('INTEROCEANICA');

INSERT INTO juzgados (nombre, ciudad) VALUES
    ('JUZGADO 5TO (PEDREGAL)', 'Panamá'),
    ('JUZGADO 4TO (PEDREGAL)', 'Panamá'),
    ('JUZGADO 1RO (PEDREGAL)', 'Panamá'),
    ('JUZGADO 3RO (PEDREGAL)', 'Panamá'),
    ('ALCALDIA DE PANAMA',     'Panamá'),
    ('CHITRE',                 'Chitré');

-- Contraseña: "admin123" (hash bcrypt de ejemplo, se regenera al iniciar)
INSERT INTO usuarios (username, password_hash, nombre, rol) VALUES
    ('admin', 'HASH_PLACEHOLDER', 'Lic. Juan Pérez', 'admin');
