-- ══════════════════════════════════════════════════
--  BASE DE DATOS DE PROVEEDORES — CRUD API REST
-- ══════════════════════════════════════════════════

CREATE DATABASE IF NOT EXISTS proveedores_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE proveedores_db;

-- Categorías de proveedores
CREATE TABLE IF NOT EXISTS categorias (
    id       INT AUTO_INCREMENT PRIMARY KEY,
    nombre   VARCHAR(100) NOT NULL UNIQUE,
    activo   BOOLEAN DEFAULT TRUE,
    creado   DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Proveedores
CREATE TABLE IF NOT EXISTS proveedores (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    nombre         VARCHAR(150) NOT NULL,
    ruc            VARCHAR(50)  UNIQUE,
    telefono       VARCHAR(30),
    email          VARCHAR(120),
    direccion      TEXT,
    categoria_id   INT,
    activo         BOOLEAN DEFAULT TRUE,
    creado         DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (categoria_id) REFERENCES categorias(id)
);

-- Productos por proveedor
CREATE TABLE IF NOT EXISTS productos (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    proveedor_id   INT NOT NULL,
    nombre         VARCHAR(150) NOT NULL,
    precio         DECIMAL(10,2),
    stock          INT DEFAULT 0,
    activo         BOOLEAN DEFAULT TRUE,
    creado         DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (proveedor_id) REFERENCES proveedores(id)
);

-- Usuarios del sistema
CREATE TABLE IF NOT EXISTS usuarios (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    username      VARCHAR(80)  NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    nombre        VARCHAR(150) NOT NULL,
    rol           ENUM('admin','usuario') DEFAULT 'usuario',
    activo        BOOLEAN DEFAULT TRUE,
    creado        DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- ── Datos de ejemplo ──────────────────────────────
INSERT INTO categorias (nombre) VALUES
    ('Tecnología'), ('Oficina'), ('Limpieza'), ('Alimentos'), ('Construcción');

INSERT INTO proveedores (nombre, ruc, telefono, email, direccion, categoria_id) VALUES
    ('Tech Solutions S.A.',  '123-456-7',  '6000-1111', 'ventas@techsol.com',    'Ave. Balboa, Panamá',    1),
    ('Suministros López',    '234-567-8',  '6000-2222', 'lopez@suministros.com', 'Vía España, Panamá',     2),
    ('Clean Pro Panamá',     '345-678-9',  '6000-3333', 'info@cleanpro.com',     'Colón, Panamá',          3),
    ('Distribuidora El Sol', '456-789-0',  '6000-4444', 'elsol@dist.com',        'David, Chiriquí',        4),
    ('Materiales Rápidos',   '567-890-1',  '6000-5555', 'ventas@matrapi.com',    'Santiago, Veraguas',     5);

INSERT INTO productos (proveedor_id, nombre, precio, stock) VALUES
    (1, 'Laptop HP 15"',        850.00, 10),
    (1, 'Mouse Inalámbrico',     25.00, 50),
    (2, 'Resma de Papel A4',      5.50, 200),
    (2, 'Bolígrafos (caja x12)',  3.00, 100),
    (3, 'Desinfectante 1L',       8.00,  80),
    (4, 'Arroz 50lb',            35.00,  60),
    (5, 'Cemento (saco)',        12.00,  40);

INSERT INTO usuarios (username, password_hash, nombre, rol) VALUES
    ('admin', 'HASH_PLACEHOLDER', 'Administrador', 'admin');
