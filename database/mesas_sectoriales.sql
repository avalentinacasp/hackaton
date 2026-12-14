CREATE DATABASE IF NOT EXISTS mesas_sectoriales CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE mesas_sectoriales;

CREATE TABLE clasificacion(id INT AUTO_INCREMENT PRIMARY KEY,nombre VARCHAR(50) NOT NULL UNIQUE);
CREATE TABLE estado(id INT AUTO_INCREMENT PRIMARY KEY,nombre VARCHAR(50) NOT NULL UNIQUE);
CREATE TABLE sector(id INT AUTO_INCREMENT PRIMARY KEY,nombre VARCHAR(100) NOT NULL UNIQUE);
CREATE TABLE mesa_sectorial(id INT AUTO_INCREMENT PRIMARY KEY,nombre VARCHAR(150) NOT NULL UNIQUE,sector_id INT NOT NULL,FOREIGN KEY(sector_id) REFERENCES sector(id));
CREATE TABLE usuario(id INT AUTO_INCREMENT PRIMARY KEY,nombre VARCHAR(150) NOT NULL,email VARCHAR(150) NOT NULL,rol ENUM('facilitador','gestor','metodologo','coordinador') NOT NULL);
CREATE TABLE organizacion(
 id INT AUTO_INCREMENT PRIMARY KEY,nombre VARCHAR(200) NOT NULL UNIQUE,clasificacion_id INT NOT NULL,
 estado_id INT NOT NULL DEFAULT 1,sector_id INT NOT NULL,ambito ENUM('nacional','internacional') NOT NULL DEFAULT 'nacional',
 pais VARCHAR(80) NOT NULL,ciudad VARCHAR(80),fecha_registro DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 creado_por INT,actualizado_por INT,FOREIGN KEY(clasificacion_id) REFERENCES clasificacion(id),
 FOREIGN KEY(estado_id) REFERENCES estado(id),FOREIGN KEY(sector_id) REFERENCES sector(id),
 FOREIGN KEY(creado_por) REFERENCES usuario(id),FOREIGN KEY(actualizado_por) REFERENCES usuario(id));
CREATE TABLE organizacion_mesa(organizacion_id INT NOT NULL,mesa_id INT NOT NULL,pertinencia TINYINT,
 PRIMARY KEY(organizacion_id,mesa_id),CHECK(pertinencia BETWEEN 1 AND 5),
 FOREIGN KEY(organizacion_id) REFERENCES organizacion(id),FOREIGN KEY(mesa_id) REFERENCES mesa_sectorial(id));
CREATE TABLE contacto(id INT AUTO_INCREMENT PRIMARY KEY,organizacion_id INT NOT NULL,nombre VARCHAR(150) NOT NULL,
 cargo VARCHAR(100),email VARCHAR(150),telefono VARCHAR(30),CHECK(email IS NOT NULL OR telefono IS NOT NULL),
 FOREIGN KEY(organizacion_id) REFERENCES organizacion(id));
CREATE TABLE gestion(id INT AUTO_INCREMENT PRIMARY KEY,organizacion_id INT NOT NULL,contacto_id INT,responsable_id INT NOT NULL,
 fecha DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,tipo ENUM('acercamiento','respuesta','seguimiento') NOT NULL,
 medio ENUM('correo','telefono','reunion','whatsapp','otro') NOT NULL,observacion TEXT NOT NULL,
 FOREIGN KEY(organizacion_id) REFERENCES organizacion(id),FOREIGN KEY(contacto_id) REFERENCES contacto(id),
 FOREIGN KEY(responsable_id) REFERENCES usuario(id));
CREATE TABLE borrador(id INT AUTO_INCREMENT PRIMARY KEY,organizacion_id INT NOT NULL,mesa_id INT NOT NULL,texto TEXT NOT NULL,
 creado_por INT NOT NULL,fecha_creacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(organizacion_id) REFERENCES organizacion(id),FOREIGN KEY(mesa_id) REFERENCES mesa_sectorial(id),
 FOREIGN KEY(creado_por) REFERENCES usuario(id));
CREATE TABLE seguimiento(id INT AUTO_INCREMENT PRIMARY KEY,organizacion_id INT NOT NULL,responsable_id INT NOT NULL,
 fecha_programada DATE NOT NULL,realizado BOOLEAN NOT NULL DEFAULT FALSE,fecha_cierre DATETIME,resultado TEXT,
 FOREIGN KEY(organizacion_id) REFERENCES organizacion(id),FOREIGN KEY(responsable_id) REFERENCES usuario(id));
CREATE TABLE historial_cambio(id INT AUTO_INCREMENT PRIMARY KEY,organizacion_id INT NOT NULL,campo VARCHAR(50) NOT NULL,
 valor_anterior VARCHAR(100),valor_nuevo VARCHAR(100),usuario_id INT,fecha DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(organizacion_id) REFERENCES organizacion(id),FOREIGN KEY(usuario_id) REFERENCES usuario(id));

DELIMITER //
CREATE TRIGGER trg_historial_organizacion AFTER UPDATE ON organizacion FOR EACH ROW
BEGIN
 IF OLD.estado_id<>NEW.estado_id THEN
  INSERT INTO historial_cambio(organizacion_id,campo,valor_anterior,valor_nuevo,usuario_id)
  VALUES(NEW.id,'estado',OLD.estado_id,NEW.estado_id,NEW.actualizado_por);
 END IF;
 IF OLD.clasificacion_id<>NEW.clasificacion_id THEN
  INSERT INTO historial_cambio(organizacion_id,campo,valor_anterior,valor_nuevo,usuario_id)
  VALUES(NEW.id,'clasificacion',OLD.clasificacion_id,NEW.clasificacion_id,NEW.actualizado_por);
 END IF;
END//
DELIMITER ;

INSERT INTO clasificacion(id,nombre) VALUES(1,'Empresa'),(2,'Academia'),(3,'Gobierno');
INSERT INTO estado(id,nombre) VALUES(1,'Identificada'),(2,'Contactada'),(3,'Con respuesta'),(4,'En seguimiento'),(5,'Vinculada'),(6,'No interesada');
INSERT INTO sector(nombre) VALUES('Tecnologías de la información'),('Agroindustria'),('Comercio'),('Turismo'),('Salud');
INSERT INTO mesa_sectorial(nombre,sector_id) VALUES('Mesa de Tecnologías de la Información',1),('Mesa de Agroindustria',2),('Mesa de Comercio',3),('Mesa de Turismo',4),('Mesa de Salud',5);
INSERT INTO usuario(nombre,email,rol) VALUES('Administrador de prueba','admin@mesas.local','coordinador');
