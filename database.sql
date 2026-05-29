-- ============================================================
-- RESET DATABASE (OPZIONALE)
-- ============================================================

DROP DATABASE IF EXISTS `myportal`;

-- ============================================================
-- CREAZIONE DATABASE
-- ============================================================

CREATE DATABASE IF NOT EXISTS `myportal`
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE `myportal`;

-- ============================================================
-- TABELLA UTENTI
-- ============================================================

CREATE TABLE IF NOT EXISTS `utenti` (
    `id` INT UNSIGNED NOT NULL AUTO_INCREMENT,
    `nome` VARCHAR(100) NOT NULL,
    `email` VARCHAR(255) NOT NULL UNIQUE,
    `password` VARCHAR(255) NOT NULL,
    `ruolo` ENUM('admin','utente') NOT NULL DEFAULT 'utente',
    `creato_il` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ============================================================
-- SESSIONI LOGIN
-- ============================================================

CREATE TABLE IF NOT EXISTS `sessioni_login` (
    `id` INT UNSIGNED NOT NULL AUTO_INCREMENT,
    `utente_id` INT UNSIGNED NOT NULL,
    `token` VARCHAR(512) NOT NULL UNIQUE,
    `scade_il` DATETIME NOT NULL,
    `creato_il` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (`id`),

    CONSTRAINT `fk_sessioni_login_utente`
    FOREIGN KEY (`utente_id`)
    REFERENCES `utenti`(`id`)
    ON DELETE CASCADE

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ============================================================
-- LOG TEACHABLE MACHINE
-- ============================================================

CREATE TABLE IF NOT EXISTS `log_teachable` (
    `id` INT UNSIGNED NOT NULL AUTO_INCREMENT,
    `classe` VARCHAR(100) NOT NULL,
    `confidenza` FLOAT NOT NULL,
    `registrato_il` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ============================================================
-- QUIZ
-- ============================================================

CREATE TABLE IF NOT EXISTS `quiz` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `titolo` VARCHAR(255) NOT NULL,
    `codice` VARCHAR(8) NOT NULL UNIQUE,
    `creato_il` DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ============================================================
-- DOMANDE
-- ============================================================

CREATE TABLE IF NOT EXISTS `domande` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `quiz_id` INT NOT NULL,
    `testo` TEXT NOT NULL,
    `tipo` ENUM('multipla','aperta') NOT NULL,

    CONSTRAINT `fk_domande_quiz`
    FOREIGN KEY (`quiz_id`)
    REFERENCES `quiz`(`id`)
    ON DELETE CASCADE

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ============================================================
-- OPZIONI RISPOSTA
-- ============================================================

CREATE TABLE IF NOT EXISTS `opzioni` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `domanda_id` INT NOT NULL,
    `testo` VARCHAR(255) NOT NULL,
    `corretta` BOOLEAN DEFAULT FALSE,

    CONSTRAINT `fk_opzioni_domande`
    FOREIGN KEY (`domanda_id`)
    REFERENCES `domande`(`id`)
    ON DELETE CASCADE

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ============================================================
-- SESSIONI QUIZ
-- ============================================================

CREATE TABLE IF NOT EXISTS `sessioni_quiz` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `quiz_id` INT NOT NULL,
    `nickname` VARCHAR(100) NOT NULL,
    `punteggio` INT DEFAULT 0,
    `tempo_secondi` FLOAT DEFAULT NULL,
    `data_gioco` DATETIME DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT `fk_sessioni_quiz`
    FOREIGN KEY (`quiz_id`)
    REFERENCES `quiz`(`id`)
    ON DELETE CASCADE

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ============================================================
-- UTENTE ADMIN DEFAULT
-- Password: admin123
-- ============================================================

INSERT INTO `utenti`
(`nome`, `email`, `password`, `ruolo`)
VALUES (
    'Admin',
    'admin@example.com',
    '$2b$12$KIXQz1dG2sXkL5QwVv3oT.4rFq1PzX7vH8nJmYcB9eD2sA6tRuWlC',
    'admin'
);