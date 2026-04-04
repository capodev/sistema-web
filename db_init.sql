CREATE DATABASE IF NOT EXISTS tienda;
USE tienda;

CREATE TABLE IF NOT EXISTS clients (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(120) NOT NULL,
  email VARCHAR(150) NOT NULL UNIQUE,
  telefono VARCHAR(80),
  direccion VARCHAR(255),
  notas TEXT,
  creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS products (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(150) NOT NULL,
  descripcion TEXT,
  categoria VARCHAR(80),
  precio DECIMAL(10,2) NOT NULL DEFAULT 0.00,
  stock INT NOT NULL DEFAULT 0,
  imagen_url VARCHAR(255),
  creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  actualizado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(80) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  email VARCHAR(150) UNIQUE,
  role VARCHAR(40) DEFAULT 'staff',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS contact_messages (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(120) NOT NULL,
  correo VARCHAR(150) NOT NULL,
  mensaje TEXT NOT NULL,
  creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

INSERT INTO products (nombre, descripcion, categoria, precio, stock, imagen_url) VALUES
  ('Desktop Gamer Fury', 'Torre completa con RTX 4070, refrigeración líquida y RGB programable.', 'PCs', 1850.00, 12, 'https://images.unsplash.com/photo-1517336714731-489689fd1ca8'),
  ('Notebook Ultraligera Atlas', '14 pulgadas, procesador i7, 16 GB de RAM y SSD NVMe de 1 TB.', 'Portátiles', 1420.00, 8, 'https://images.unsplash.com/photo-1517336714731-489689fd1ca8'),
  ('Kit RGB + Ventiladores', 'Cinco ventiladores ARGB y controlador dedicado.', 'Componentes', 120.00, 45, 'https://images.unsplash.com/photo-1517336714731-489689fd1ca8'),
  ('Monitor Curvo 32" Pro', 'Resolución QHD, 165 Hz y sincronización adaptativa.', 'Accesorios', 620.00, 9, 'https://images.unsplash.com/photo-1517336714731-489689fd1ca8');

INSERT INTO clients (nombre, email, telefono, direccion, notas) VALUES
  ('Gonzalo Delgado', 'gonzalo@techstore.com', '+593987654321', 'Av. 10 de Agosto 203', 'Cliente corporativo enfocado en estaciones de trabajo.'),
  ('María Ochoa', 'maria@designerhub.ec', '+593997551122', 'Quito, Ecuador', 'Compra frecuente de periféricos y componentes.');

use tienda;
show tables;
select * from users;
select * from contact_messages;