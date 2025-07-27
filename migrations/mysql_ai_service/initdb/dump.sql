-- MySQL dump 10.13  Distrib 8.0.42-33, for Linux (x86_64)
--
-- Host: localhost    Database: semchuk_info2
-- ------------------------------------------------------
-- Server version	8.0.42-33

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;
/*!50717 SELECT COUNT(*) INTO @rocksdb_has_p_s_session_variables FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_SCHEMA = 'performance_schema' AND TABLE_NAME = 'session_variables' */;
/*!50717 SET @rocksdb_get_is_supported = IF (@rocksdb_has_p_s_session_variables, 'SELECT COUNT(*) INTO @rocksdb_is_supported FROM performance_schema.session_variables WHERE VARIABLE_NAME=\'rocksdb_bulk_load\'', 'SELECT 0') */;
/*!50717 PREPARE s FROM @rocksdb_get_is_supported */;
/*!50717 EXECUTE s */;
/*!50717 DEALLOCATE PREPARE s */;
/*!50717 SET @rocksdb_enable_bulk_load = IF (@rocksdb_is_supported, 'SET SESSION rocksdb_bulk_load = 1', 'SET @rocksdb_dummy_bulk_load = 0') */;
/*!50717 PREPARE s FROM @rocksdb_enable_bulk_load */;
/*!50717 EXECUTE s */;
/*!50717 DEALLOCATE PREPARE s */;

--
-- Table structure for table `crm_accessRoleFiles`
--

DROP TABLE IF EXISTS `crm_accessRoleFiles`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_accessRoleFiles` (
  `id` int NOT NULL AUTO_INCREMENT,
  `fileId` int NOT NULL COMMENT 'ID файла',
  `roleId` int NOT NULL COMMENT 'ID роли',
  PRIMARY KEY (`id`),
  KEY `roleId` (`roleId`),
  KEY `fileId` (`fileId`)
) ENGINE=InnoDB AUTO_INCREMENT=117289 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_accessToFile`
--

DROP TABLE IF EXISTS `crm_accessToFile`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_accessToFile` (
  `id` int NOT NULL AUTO_INCREMENT,
  `typeId` int DEFAULT NULL COMMENT 'Идентификатор типа файла',
  `roleId` int DEFAULT NULL COMMENT 'Идентификатор роли',
  `userId` int DEFAULT NULL COMMENT 'Идентификатор пользователя',
  `status` int DEFAULT NULL COMMENT 'Статус',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `roleId` (`roleId`),
  KEY `typeId` (`typeId`),
  KEY `status` (`status`)
) ENGINE=InnoDB AUTO_INCREMENT=592 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_accessUserFiles`
--

DROP TABLE IF EXISTS `crm_accessUserFiles`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_accessUserFiles` (
  `id` int NOT NULL AUTO_INCREMENT,
  `fileId` int NOT NULL COMMENT 'ID файла',
  `userId` int NOT NULL COMMENT 'ID пользователя',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `fileId` (`fileId`)
) ENGINE=InnoDB AUTO_INCREMENT=22921 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_accounts`
--

DROP TABLE IF EXISTS `crm_accounts`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_accounts` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `clientId` int NOT NULL COMMENT 'Контрагент',
  `projectId` int DEFAULT NULL,
  `number` varchar(255) NOT NULL COMMENT 'Номер',
  `title` varchar(255) NOT NULL COMMENT 'Наименование',
  `sum` decimal(15,2) NOT NULL COMMENT 'Сумма',
  `purpose` int NOT NULL COMMENT 'Цель',
  `comment` text NOT NULL COMMENT 'Комментарий',
  `date` datetime NOT NULL COMMENT 'Дата',
  `expDate` datetime NOT NULL COMMENT 'Оплатить до',
  `status` int NOT NULL DEFAULT '3' COMMENT 'Статус',
  `statusUpdated` datetime NOT NULL COMMENT 'Статус изменен',
  `userId` int NOT NULL COMMENT 'Отправитель',
  `matchingUserId` int DEFAULT NULL,
  `matchingComment` text,
  `newAccount` int NOT NULL DEFAULT '1',
  `newPayment` int NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `projectId` (`projectId`),
  KEY `clientId` (`clientId`),
  KEY `purpose` (`purpose`),
  KEY `number` (`number`),
  KEY `title` (`title`),
  KEY `sum` (`sum`),
  KEY `comment` (`comment`(255)),
  KEY `date` (`date`),
  KEY `expDate` (`expDate`),
  KEY `status` (`status`),
  KEY `statusUpdated` (`statusUpdated`),
  KEY `matchingUserId` (`matchingUserId`),
  KEY `matchingComment` (`matchingComment`(255)),
  KEY `newAccount` (`newAccount`),
  KEY `newPayment` (`newPayment`),
  CONSTRAINT `crm_accounts_ibfk_1` FOREIGN KEY (`userId`) REFERENCES `crm_user` (`id`),
  CONSTRAINT `crm_accounts_ibfk_2` FOREIGN KEY (`clientId`) REFERENCES `crm_client` (`id`),
  CONSTRAINT `crm_accounts_ibfk_3` FOREIGN KEY (`purpose`) REFERENCES `crm_accountsCategories` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=4842 DEFAULT CHARSET=utf8mb3 COMMENT='Входящие счета на оплату';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_accountsCategories`
--

DROP TABLE IF EXISTS `crm_accountsCategories`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_accountsCategories` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(255) NOT NULL COMMENT 'Цель',
  `categories` int NOT NULL COMMENT 'Категории затрат',
  PRIMARY KEY (`id`),
  KEY `crm_accountsCategories_ibfk_1` (`categories`),
  KEY `name` (`name`),
  CONSTRAINT `crm_accountsCategories_ibfk_1` FOREIGN KEY (`categories`) REFERENCES `crm_accountsCategoriesName` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=41 DEFAULT CHARSET=utf8mb3 COMMENT='Цели оплаты счетов';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_accountsCategoriesName`
--

DROP TABLE IF EXISTS `crm_accountsCategoriesName`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_accountsCategoriesName` (
  `id` int NOT NULL,
  `name` varchar(40) NOT NULL,
  UNIQUE KEY `id` (`id`),
  KEY `name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_accountsDocuments`
--

DROP TABLE IF EXISTS `crm_accountsDocuments`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_accountsDocuments` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `userId` int NOT NULL COMMENT 'Загрузил',
  `docName` varchar(255) NOT NULL COMMENT 'Имя документа',
  `fileName` varchar(255) NOT NULL COMMENT 'Имя файла',
  `accountId` int NOT NULL COMMENT 'Счет',
  `created` datetime NOT NULL COMMENT 'Загружен',
  `updated` datetime DEFAULT NULL COMMENT 'Изменен',
  `status` int NOT NULL DEFAULT '1' COMMENT 'Статус',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `docName` (`docName`),
  KEY `fileName` (`fileName`),
  KEY `accountId` (`accountId`),
  KEY `created` (`created`),
  KEY `updated` (`updated`),
  KEY `status` (`status`)
) ENGINE=InnoDB AUTO_INCREMENT=4855 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_accountsHistory`
--

DROP TABLE IF EXISTS `crm_accountsHistory`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_accountsHistory` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `accountId` int NOT NULL COMMENT 'ID счета',
  `field` varchar(255) NOT NULL COMMENT 'Измененное поле',
  `userId` int NOT NULL COMMENT 'Изменил',
  `oldValue` text NOT NULL COMMENT 'Старое значение',
  `newValue` text NOT NULL COMMENT 'Новое значение',
  `created` datetime NOT NULL COMMENT 'Дата',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `accountId` (`accountId`),
  KEY `field` (`field`),
  KEY `oldValue` (`oldValue`(255)),
  KEY `newValue` (`newValue`(255)),
  KEY `created` (`created`),
  CONSTRAINT `crm_accountsHistory_ibfk_1` FOREIGN KEY (`accountId`) REFERENCES `crm_accounts` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=159 DEFAULT CHARSET=utf8mb3 COMMENT='История изменений счетов на оплату';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_accountsPayments`
--

DROP TABLE IF EXISTS `crm_accountsPayments`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_accountsPayments` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'id',
  `accountId` int NOT NULL COMMENT 'Номер счета',
  `userId` int NOT NULL COMMENT 'Оплатил',
  `sum` decimal(15,2) NOT NULL COMMENT 'Сумма',
  `comment` text NOT NULL COMMENT 'Комментарий',
  `date` datetime NOT NULL COMMENT 'Дата',
  `fileName` varchar(255) DEFAULT NULL COMMENT 'Имя файла',
  `file` varchar(255) DEFAULT NULL COMMENT 'Платежка',
  `status` int NOT NULL DEFAULT '1' COMMENT 'Статус',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `accountId` (`accountId`),
  KEY `sum` (`sum`),
  KEY `comment` (`comment`(255)),
  KEY `date` (`date`),
  KEY `fileName` (`fileName`),
  KEY `file` (`file`),
  KEY `status` (`status`),
  CONSTRAINT `crm_accountsPayments_ibfk_1` FOREIGN KEY (`accountId`) REFERENCES `crm_accounts` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `crm_accountsPayments_ibfk_2` FOREIGN KEY (`userId`) REFERENCES `crm_user` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=4813 DEFAULT CHARSET=utf8mb3 COMMENT='Оплаченные входящие счета ';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_actions`
--

DROP TABLE IF EXISTS `crm_actions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_actions` (
  `id` int NOT NULL AUTO_INCREMENT,
  `uid` int NOT NULL,
  `req` varchar(255) NOT NULL,
  `date` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `uid` (`uid`),
  KEY `req` (`req`),
  KEY `date` (`date`)
) ENGINE=InnoDB AUTO_INCREMENT=131 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_activeProjectsCounter`
--

DROP TABLE IF EXISTS `crm_activeProjectsCounter`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_activeProjectsCounter` (
  `id` int NOT NULL AUTO_INCREMENT,
  `counter` int NOT NULL,
  `date` date NOT NULL,
  PRIMARY KEY (`id`),
  KEY `counter` (`counter`),
  KEY `date` (`date`)
) ENGINE=InnoDB AUTO_INCREMENT=2280 DEFAULT CHARSET=utf8mb3 COMMENT='Счетчик активных проектов';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_alerts`
--

DROP TABLE IF EXISTS `crm_alerts`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_alerts` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `html` text NOT NULL,
  `recipient` int unsigned NOT NULL,
  `date` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `html` (`html`(255)),
  KEY `recipient` (`recipient`),
  KEY `date` (`date`)
) ENGINE=InnoDB AUTO_INCREMENT=4415 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_alertsAccess`
--

DROP TABLE IF EXISTS `crm_alertsAccess`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_alertsAccess` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `roleId` int unsigned DEFAULT NULL,
  `userId` int unsigned DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `roleId` (`roleId`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_announces`
--

DROP TABLE IF EXISTS `crm_announces`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_announces` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `title` varchar(255) NOT NULL COMMENT 'Заголовок',
  `text` text NOT NULL COMMENT 'Текст сообщения',
  `userId` int NOT NULL COMMENT 'Оставил',
  `type` int NOT NULL COMMENT 'Тип',
  `date` date NOT NULL COMMENT 'Дата',
  `endDate` date NOT NULL COMMENT 'Закончить',
  `status` int NOT NULL DEFAULT '1' COMMENT 'Статус',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `title` (`title`),
  KEY `text` (`text`(255)),
  KEY `type` (`type`),
  KEY `date` (`date`),
  KEY `endDate` (`endDate`),
  KEY `status` (`status`)
) ENGINE=InnoDB AUTO_INCREMENT=26 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_answers`
--

DROP TABLE IF EXISTS `crm_answers`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_answers` (
  `id` int NOT NULL AUTO_INCREMENT,
  `questionId` int NOT NULL,
  `answer` text NOT NULL,
  `score` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `questionId` (`questionId`),
  KEY `answer` (`answer`(255)),
  KEY `score` (`score`)
) ENGINE=InnoDB AUTO_INCREMENT=148 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_averageLeadTimeHistory`
--

DROP TABLE IF EXISTS `crm_averageLeadTimeHistory`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_averageLeadTimeHistory` (
  `id` int NOT NULL AUTO_INCREMENT,
  `taskId` int NOT NULL,
  `value` int NOT NULL,
  `datetime` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `taskId` (`taskId`),
  KEY `value` (`value`),
  KEY `datetime` (`datetime`),
  CONSTRAINT `crm_averageLeadTimeHistory_ibfk_1` FOREIGN KEY (`taskId`) REFERENCES `crm_projectsOptionsList` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=17494 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_banks`
--

DROP TABLE IF EXISTS `crm_banks`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_banks` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(255) NOT NULL,
  `bik` varchar(255) NOT NULL,
  `correspondentAccount` varchar(255) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `name` (`name`),
  KEY `bik` (`bik`),
  KEY `correspondentAccount` (`correspondentAccount`)
) ENGINE=InnoDB AUTO_INCREMENT=10 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_blockip`
--

DROP TABLE IF EXISTS `crm_blockip`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_blockip` (
  `id` int NOT NULL AUTO_INCREMENT,
  `ip` varchar(15) DEFAULT NULL COMMENT 'IP',
  `username` varchar(100) DEFAULT NULL COMMENT 'Логин',
  `finishTimeBlock` datetime DEFAULT NULL COMMENT 'Время окончания блокировки',
  `countErrors` int DEFAULT NULL COMMENT 'Количество ошибок при вводе',
  `lastActivity` datetime NOT NULL COMMENT 'Последняя активность',
  PRIMARY KEY (`id`),
  KEY `finishTimeBlock` (`finishTimeBlock`),
  KEY `ip` (`ip`),
  KEY `username` (`username`),
  KEY `countErrors` (`countErrors`),
  KEY `lastActivity` (`lastActivity`)
) ENGINE=InnoDB AUTO_INCREMENT=1763 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_brigades`
--

DROP TABLE IF EXISTS `crm_brigades`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_brigades` (
  `id` int NOT NULL AUTO_INCREMENT,
  `IdUser` int NOT NULL DEFAULT '0',
  `IdContractor` int DEFAULT NULL,
  PRIMARY KEY (`id`,`IdUser`),
  KEY `IdUser` (`IdUser`),
  KEY `IdContractor` (`IdContractor`)
) ENGINE=InnoDB AUTO_INCREMENT=24 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_cablePieces`
--

DROP TABLE IF EXISTS `crm_cablePieces`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_cablePieces` (
  `id` int NOT NULL AUTO_INCREMENT,
  `materialId` int NOT NULL,
  `length` float NOT NULL,
  `remainingLength` float NOT NULL,
  `drumNumber` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `materialId` (`materialId`),
  KEY `length` (`length`),
  KEY `remainingLength` (`remainingLength`),
  KEY `drumNumber` (`drumNumber`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_cableRequirements`
--

DROP TABLE IF EXISTS `crm_cableRequirements`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_cableRequirements` (
  `id` int NOT NULL AUTO_INCREMENT,
  `projectId` int NOT NULL,
  `materialId` int NOT NULL,
  `lengthTaken` float NOT NULL,
  `customer` varchar(255) DEFAULT NULL,
  `section` varchar(255) DEFAULT NULL,
  `takenBy` varchar(255) DEFAULT NULL,
  `date` date DEFAULT NULL,
  `cablePieceId` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `projectId` (`projectId`),
  KEY `materialId` (`materialId`),
  KEY `lengthTaken` (`lengthTaken`),
  KEY `customer` (`customer`),
  KEY `section` (`section`),
  KEY `takenBy` (`takenBy`),
  KEY `date` (`date`),
  KEY `cablePieceId` (`cablePieceId`),
  CONSTRAINT `crm_cableRequirements_ibfk_1` FOREIGN KEY (`projectId`) REFERENCES `crm_projects` (`id`),
  CONSTRAINT `crm_cableRequirements_ibfk_2` FOREIGN KEY (`materialId`) REFERENCES `crm_materials` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_calendarAccess`
--

DROP TABLE IF EXISTS `crm_calendarAccess`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_calendarAccess` (
  `id` int NOT NULL AUTO_INCREMENT,
  `userId` int NOT NULL,
  `viewScope` tinyint NOT NULL DEFAULT '0',
  `editScope` tinyint NOT NULL DEFAULT '0',
  `departmentId` int DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=8 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_calendarCategories`
--

DROP TABLE IF EXISTS `crm_calendarCategories`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_calendarCategories` (
  `id` int NOT NULL AUTO_INCREMENT,
  `groupId` int NOT NULL,
  `color` char(7) NOT NULL,
  `createdAt` datetime NOT NULL,
  `updatedAt` datetime NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=9 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_calendarTasks`
--

DROP TABLE IF EXISTS `crm_calendarTasks`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_calendarTasks` (
  `id` int NOT NULL AUTO_INCREMENT,
  `title` varchar(255) NOT NULL,
  `startTime` datetime NOT NULL,
  `endTime` datetime NOT NULL,
  `description` text,
  `category` varchar(255) CHARACTER SET utf8mb3 COLLATE utf8mb3_general_ci NOT NULL,
  `createdBy` int NOT NULL,
  `updatedBy` int DEFAULT NULL,
  `recurrence` enum('none','daily','weekly','monthly') NOT NULL DEFAULT 'none',
  `attachment` varchar(500) DEFAULT NULL,
  `externalKey` varchar(255) DEFAULT NULL COMMENT 'Уникальный внешний ключ для связей (например, courier_123)',
  `userId` int NOT NULL,
  `projectId` int DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=6784 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_calendarTasksLogs`
--

DROP TABLE IF EXISTS `crm_calendarTasksLogs`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_calendarTasksLogs` (
  `id` int NOT NULL AUTO_INCREMENT,
  `taskId` int NOT NULL,
  `userId` int NOT NULL,
  `action` enum('created','updated','moved','deleted','resized') NOT NULL,
  `details` text NOT NULL,
  `createdAt` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=446 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_candidates`
--

DROP TABLE IF EXISTS `crm_candidates`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_candidates` (
  `id` int NOT NULL AUTO_INCREMENT,
  `firstName` varchar(255) NOT NULL,
  `lastName` varchar(255) DEFAULT NULL,
  `patronymic` varchar(255) DEFAULT NULL,
  `birthYear` int NOT NULL,
  `phoneNumber` varchar(15) NOT NULL,
  `metroStation` varchar(255) NOT NULL,
  `vacancyId` int NOT NULL,
  `answers` text,
  `totalScore` int DEFAULT '0',
  PRIMARY KEY (`id`),
  KEY `firstName` (`firstName`),
  KEY `lastName` (`lastName`),
  KEY `patronymic` (`patronymic`),
  KEY `birthYear` (`birthYear`),
  KEY `phoneNumber` (`phoneNumber`),
  KEY `metroStation` (`metroStation`),
  KEY `vacancyId` (`vacancyId`)
) ENGINE=InnoDB AUTO_INCREMENT=38 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_categories`
--

DROP TABLE IF EXISTS `crm_categories`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_categories` (
  `id` int NOT NULL AUTO_INCREMENT,
  `categories` text NOT NULL,
  PRIMARY KEY (`id`),
  KEY `categories` (`categories`(255))
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_client`
--

DROP TABLE IF EXISTS `crm_client`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_client` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(250) NOT NULL COMMENT 'Название',
  `fullName` text COMMENT 'Полное название',
  `legalAddress` varchar(250) DEFAULT NULL COMMENT 'Юридический адрес',
  `actualAddress` varchar(250) DEFAULT NULL COMMENT 'Фактический адрес',
  `contactName` varchar(250) NOT NULL DEFAULT '' COMMENT 'Контактное лицо',
  `postContactName` varchar(250) NOT NULL DEFAULT '' COMMENT 'Должность',
  `phone` varchar(250) NOT NULL DEFAULT '' COMMENT 'Телефон',
  `fax` varchar(250) NOT NULL DEFAULT '' COMMENT 'Факс',
  `email` varchar(100) NOT NULL DEFAULT '' COMMENT 'E-mail',
  `clientType` int DEFAULT NULL COMMENT 'Поставщик/Заказчик',
  `contactNameTech` varchar(255) NOT NULL DEFAULT '',
  `postContactNameTech` varchar(255) NOT NULL DEFAULT '',
  `phoneTech` varchar(255) NOT NULL DEFAULT '',
  `emailTech` varchar(255) NOT NULL DEFAULT '',
  `contactNameFinance` varchar(255) NOT NULL DEFAULT '',
  `postContactNameFinance` varchar(255) NOT NULL DEFAULT '',
  `phoneFinance` varchar(255) NOT NULL DEFAULT '',
  `emailFinance` varchar(255) NOT NULL DEFAULT '',
  `orgPhone` varchar(255) NOT NULL DEFAULT '',
  `inn` varchar(100) DEFAULT NULL COMMENT 'ИНН',
  `kpp` varchar(100) DEFAULT NULL COMMENT 'КПП',
  `okpo` varchar(100) DEFAULT NULL COMMENT 'ОКПО',
  `ogrn` varchar(100) DEFAULT NULL COMMENT 'ОГРН',
  `paymentAccount` varchar(100) DEFAULT NULL COMMENT 'Расчётный счёт',
  `correspondentAccount` varchar(100) DEFAULT NULL COMMENT 'Корреспондентский счёт',
  `bank` varchar(100) DEFAULT NULL COMMENT 'Название банка',
  `bik` varchar(100) DEFAULT NULL COMMENT 'БИК банка',
  `okpoBank` varchar(100) DEFAULT NULL COMMENT 'ОКПО банка',
  `officialSurname` varchar(100) DEFAULT NULL COMMENT 'Фамилия представителя компании подписывающего договор в именительном падеже',
  `officialFullName` varchar(150) DEFAULT NULL COMMENT 'ФИО представителя компании подписывающего договор в родительном падеже',
  `postOfficial` varchar(150) DEFAULT NULL COMMENT 'Должность представителя компании подписывающего договор в именительном падеже',
  `postOfficial1` varchar(150) DEFAULT NULL COMMENT 'Должность представителя компании подписывающего договор в родительном падеже',
  `phoneFinishWork` varchar(250) DEFAULT NULL COMMENT 'Номер телефона для сообщения окончания работ',
  `document` varchar(50) DEFAULT NULL COMMENT 'Документ, на основании которого представитель компании имеет право подписи, в родительном падеже',
  `clientContractNumber` varchar(100) NOT NULL DEFAULT '',
  `clientContractDate` date NOT NULL,
  `daysToPay` int NOT NULL COMMENT 'Дней на оплату',
  `mgtsContractNumber` varchar(100) NOT NULL,
  `mgtsContractDate` date NOT NULL,
  `notice` text COMMENT 'Комментарии',
  `userId` int DEFAULT NULL COMMENT 'Создал',
  `cableNumber` int NOT NULL DEFAULT '0',
  `testContract` int NOT NULL DEFAULT '0',
  `emergencies` int NOT NULL DEFAULT '1',
  `createdAt` datetime NOT NULL COMMENT 'Время создания',
  `deleted` int DEFAULT NULL COMMENT 'отметка об удалении',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `name` (`name`),
  KEY `fullName` (`fullName`(255)),
  KEY `legalAddress` (`legalAddress`),
  KEY `actualAddress` (`actualAddress`),
  KEY `contactName` (`contactName`),
  KEY `postContactName` (`postContactName`),
  KEY `phone` (`phone`),
  KEY `fax` (`fax`),
  KEY `email` (`email`),
  KEY `clientType` (`clientType`),
  KEY `contactNameTech` (`contactNameTech`),
  KEY `postContactNameTech` (`postContactNameTech`),
  KEY `phoneTech` (`phoneTech`),
  KEY `emailTech` (`emailTech`),
  KEY `contactNameFinance` (`contactNameFinance`),
  KEY `postContactNameFinance` (`postContactNameFinance`),
  KEY `phoneFinance` (`phoneFinance`),
  KEY `emailFinance` (`emailFinance`),
  KEY `orgPhone` (`orgPhone`),
  KEY `inn` (`inn`),
  KEY `kpp` (`kpp`),
  KEY `okpo` (`okpo`),
  KEY `ogrn` (`ogrn`),
  KEY `paymentAccount` (`paymentAccount`),
  KEY `correspondentAccount` (`correspondentAccount`),
  KEY `bank` (`bank`),
  KEY `bik` (`bik`),
  KEY `okpoBank` (`okpoBank`),
  KEY `officialSurname` (`officialSurname`),
  KEY `officialFullName` (`officialFullName`),
  KEY `postOfficial` (`postOfficial`),
  KEY `postOfficial1` (`postOfficial1`),
  KEY `phoneFinishWork` (`phoneFinishWork`),
  KEY `document` (`document`),
  KEY `clientContractNumber` (`clientContractNumber`),
  KEY `clientContractDate` (`clientContractDate`),
  KEY `daysToPay` (`daysToPay`),
  KEY `mgtsContractNumber` (`mgtsContractNumber`),
  KEY `mgtsContractDate` (`mgtsContractDate`),
  KEY `notice` (`notice`(255)),
  KEY `cableNumber` (`cableNumber`),
  KEY `testContract` (`testContract`),
  KEY `emergencies` (`emergencies`),
  KEY `createdAt` (`createdAt`),
  KEY `deleted` (`deleted`)
) ENGINE=InnoDB AUTO_INCREMENT=823 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_clientContact`
--

DROP TABLE IF EXISTS `crm_clientContact`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_clientContact` (
  `id` int NOT NULL AUTO_INCREMENT,
  `clientId` int NOT NULL,
  `contactName` varchar(150) NOT NULL,
  `postContactName` varchar(150) NOT NULL,
  `phone` varchar(50) NOT NULL,
  `extensionPhone` varchar(20) NOT NULL,
  `email` varchar(50) NOT NULL,
  `userId` int NOT NULL COMMENT 'Создал',
  `mailing` int NOT NULL,
  `active` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `clientId` (`clientId`),
  KEY `contactName` (`contactName`),
  KEY `postContactName` (`postContactName`),
  KEY `phone` (`phone`),
  KEY `extensionPhone` (`extensionPhone`),
  KEY `email` (`email`),
  KEY `userId` (`userId`),
  KEY `mailing` (`mailing`),
  KEY `active` (`active`),
  CONSTRAINT `crm_clientContact_ibfk_1` FOREIGN KEY (`clientId`) REFERENCES `crm_client` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=326 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_contract`
--

DROP TABLE IF EXISTS `crm_contract`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_contract` (
  `id` int NOT NULL AUTO_INCREMENT,
  `documentId` int DEFAULT NULL COMMENT 'ID проекта',
  `contragentId` int DEFAULT NULL COMMENT 'ID пользователя',
  `contact` varchar(255) DEFAULT NULL COMMENT 'Контакты',
  `notice` text COMMENT 'Описание',
  `created` datetime DEFAULT NULL COMMENT 'Создан',
  `updated` timestamp NULL DEFAULT NULL COMMENT 'Обновлён',
  PRIMARY KEY (`id`),
  KEY `documentId` (`documentId`),
  KEY `contragentId` (`contragentId`),
  KEY `contact` (`contact`),
  KEY `notice` (`notice`(255)),
  KEY `created` (`created`),
  KEY `updated` (`updated`)
) ENGINE=InnoDB AUTO_INCREMENT=4615 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_contractor`
--

DROP TABLE IF EXISTS `crm_contractor`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_contractor` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(50) NOT NULL,
  `phone` varchar(11) NOT NULL,
  `profiles` json NOT NULL,
  `rating` int NOT NULL,
  `balance` int NOT NULL,
  `set1` varchar(150) NOT NULL,
  `set2` varchar(150) NOT NULL,
  `comment` varchar(200) NOT NULL,
  `deleted` int NOT NULL COMMENT 'Активность',
  `dateTime` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `name` (`name`),
  KEY `phone` (`phone`),
  KEY `rating` (`rating`),
  KEY `balance` (`balance`),
  KEY `set1` (`set1`),
  KEY `set2` (`set2`),
  KEY `comment` (`comment`),
  KEY `deleted` (`deleted`),
  KEY `dateTime` (`dateTime`)
) ENGINE=InnoDB AUTO_INCREMENT=86 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_contractorList`
--

DROP TABLE IF EXISTS `crm_contractorList`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_contractorList` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(80) NOT NULL,
  `surname` varchar(80) NOT NULL,
  `patronymic` varchar(50) NOT NULL,
  `birthday` date NOT NULL,
  `grupNum` varchar(3) NOT NULL,
  `passportSer` varchar(4) NOT NULL,
  `pasportNum` varchar(6) NOT NULL,
  `issueD` varchar(10) NOT NULL,
  `issueBy` varchar(200) NOT NULL,
  `registration` varchar(200) NOT NULL,
  `brigadesId` int NOT NULL,
  `certificateNum` varchar(6) NOT NULL,
  `active` int NOT NULL,
  `position` int NOT NULL,
  `role` json NOT NULL,
  `phone` varchar(15) DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `brigadesId` (`brigadesId`),
  KEY `name` (`name`),
  KEY `surname` (`surname`),
  KEY `patronymic` (`patronymic`),
  KEY `birthday` (`birthday`),
  KEY `grupNum` (`grupNum`),
  KEY `passportSer` (`passportSer`),
  KEY `pasportNum` (`pasportNum`),
  KEY `issueD` (`issueD`),
  KEY `issueBy` (`issueBy`),
  KEY `registration` (`registration`),
  KEY `certificateNum` (`certificateNum`),
  CONSTRAINT `crm_contractorList_ibfk_1` FOREIGN KEY (`brigadesId`) REFERENCES `crm_contractor` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=88 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_contractorRating`
--

DROP TABLE IF EXISTS `crm_contractorRating`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_contractorRating` (
  `id` int NOT NULL AUTO_INCREMENT,
  `contractorId` int DEFAULT NULL,
  `userId` int DEFAULT NULL,
  `value` json DEFAULT NULL,
  `dateTime` datetime DEFAULT NULL,
  `value_index` varchar(255) GENERATED ALWAYS AS (json_unquote(json_extract(`value`,_utf8mb3'$.path'))) STORED,
  PRIMARY KEY (`id`),
  KEY `contractorId` (`contractorId`),
  KEY `userId` (`userId`),
  KEY `value_index` (`value_index`),
  KEY `dateTime` (`dateTime`),
  CONSTRAINT `crm_contractorRating_ibfk_1` FOREIGN KEY (`contractorId`) REFERENCES `crm_contractorWork` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=353 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_contractorWork`
--

DROP TABLE IF EXISTS `crm_contractorWork`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_contractorWork` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT ' №',
  `nameId` int NOT NULL COMMENT 'id подрядчика',
  `projectId` int NOT NULL COMMENT 'id проекта',
  `optionId` int NOT NULL COMMENT 'id задачи',
  `timeStart` datetime NOT NULL COMMENT 'Время начала',
  `timeStop` datetime DEFAULT NULL COMMENT 'Время завершения',
  `cost` int DEFAULT NULL COMMENT 'Стоимость работ',
  `expenseId` int DEFAULT NULL COMMENT 'Номер фин заявки	',
  `rating` decimal(10,2) DEFAULT NULL COMMENT 'Рейтинг',
  `access` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `projectId` (`projectId`),
  KEY `nameId` (`nameId`),
  KEY `optionId` (`optionId`),
  KEY `timeStart` (`timeStart`),
  KEY `timeStop` (`timeStop`),
  KEY `cost` (`cost`),
  KEY `expenseId` (`expenseId`),
  KEY `rating` (`rating`),
  KEY `access` (`access`),
  CONSTRAINT `crm_contractorWork_ibfk_1` FOREIGN KEY (`projectId`) REFERENCES `crm_projects` (`id`),
  CONSTRAINT `crm_contractorWork_ibfk_2` FOREIGN KEY (`nameId`) REFERENCES `crm_contractor` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `crm_contractorWork_ibfk_3` FOREIGN KEY (`optionId`) REFERENCES `crm_projectsOptions` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=3382 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_contracts`
--

DROP TABLE IF EXISTS `crm_contracts`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_contracts` (
  `id` int NOT NULL AUTO_INCREMENT,
  `clientId` int NOT NULL,
  `contractNumber` varchar(255) NOT NULL,
  `date` date NOT NULL,
  `contactName` varchar(255) NOT NULL,
  `contactPhone` varchar(255) NOT NULL,
  `contactEmail` varchar(255) NOT NULL,
  `fileDiskName` varchar(255) NOT NULL,
  `fileDbName` varchar(255) NOT NULL,
  `status` int NOT NULL DEFAULT '1',
  PRIMARY KEY (`id`),
  KEY `clientId` (`clientId`),
  KEY `contractNumber` (`contractNumber`),
  KEY `date` (`date`),
  KEY `contactName` (`contactName`),
  KEY `contactPhone` (`contactPhone`),
  KEY `contactEmail` (`contactEmail`),
  KEY `fileDiskName` (`fileDiskName`),
  KEY `fileDbName` (`fileDbName`),
  KEY `status` (`status`),
  CONSTRAINT `crm_contracts_ibfk_1` FOREIGN KEY (`clientId`) REFERENCES `crm_client` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=26 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_courierSchedule`
--

DROP TABLE IF EXISTS `crm_courierSchedule`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_courierSchedule` (
  `scheduleId` int NOT NULL AUTO_INCREMENT,
  `courierId` int NOT NULL,
  `dayOfWeek` enum('Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday') CHARACTER SET utf8mb3 COLLATE utf8mb3_general_ci NOT NULL,
  `active` tinyint(1) NOT NULL DEFAULT '1',
  PRIMARY KEY (`scheduleId`),
  KEY `dayOfWeek` (`dayOfWeek`),
  KEY `active` (`active`)
) ENGINE=InnoDB AUTO_INCREMENT=15 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_courierTasks`
--

DROP TABLE IF EXISTS `crm_courierTasks`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_courierTasks` (
  `taskId` int NOT NULL AUTO_INCREMENT,
  `userId` int NOT NULL,
  `courierId` int DEFAULT NULL,
  `cost` decimal(10,2) DEFAULT NULL,
  `projectId` int NOT NULL,
  `description` text NOT NULL,
  `destination` varchar(255) NOT NULL,
  `recipient` varchar(255) NOT NULL,
  `taskType` enum('delivery','waitSign','pickup') NOT NULL,
  `startTime` datetime NOT NULL,
  `endTime` datetime NOT NULL,
  `comments` text,
  `urgent` tinyint(1) NOT NULL DEFAULT '0',
  `status` enum('pending','inProgress','completed','onHold','cancelled') NOT NULL DEFAULT 'pending',
  `createdAt` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`taskId`),
  KEY `userId` (`userId`),
  KEY `description` (`description`(255)),
  KEY `destination` (`destination`),
  KEY `recipient` (`recipient`),
  KEY `comments` (`comments`(255)),
  KEY `urgent` (`urgent`),
  KEY `status` (`status`),
  KEY `createdAt` (`createdAt`),
  KEY `fk_crm_courierTasks_couriers` (`courierId`),
  CONSTRAINT `fk_crm_courierTasks_couriers` FOREIGN KEY (`courierId`) REFERENCES `crm_couriers` (`courierId`) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=45 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_couriers`
--

DROP TABLE IF EXISTS `crm_couriers`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_couriers` (
  `courierId` int NOT NULL AUTO_INCREMENT COMMENT 'Первичный ключ (ID курьера)',
  `fullName` varchar(255) NOT NULL COMMENT 'ФИО курьера',
  `phone` varchar(50) DEFAULT NULL COMMENT 'Телефон курьера',
  `courierType` enum('staff','contractor') NOT NULL DEFAULT 'staff' COMMENT 'Тип курьера: штатный или подрядчик',
  `rate` decimal(10,2) DEFAULT '0.00' COMMENT 'Ставка (для подрядчика)',
  `isActive` tinyint(1) NOT NULL DEFAULT '1' COMMENT 'Активен ли курьер (1 = да, 0 = нет)',
  `createdAt` datetime NOT NULL COMMENT 'Дата создания записи',
  `updatedAt` datetime NOT NULL COMMENT 'Дата обновления записи',
  PRIMARY KEY (`courierId`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb3 COMMENT='Справочник курьеров (штат и подряд)';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_dailyAnalytics`
--

DROP TABLE IF EXISTS `crm_dailyAnalytics`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_dailyAnalytics` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'id',
  `newProjects` int DEFAULT NULL COMMENT 'Колличество новых проектов ',
  `completedProjects` int DEFAULT NULL COMMENT 'Колличество выполненых проектов',
  `projectsWork` int DEFAULT NULL COMMENT 'Колличество проектов в работе',
  `emergencyTasks` int DEFAULT NULL COMMENT 'Колличество новых аварийных заявок',
  `sumAllProjects` decimal(15,2) DEFAULT NULL COMMENT 'Сумма всех заключенных проектов',
  `sumComplProjects` decimal(15,2) DEFAULT NULL COMMENT 'Сумма выполненых проектов',
  `sumContractsWork` decimal(15,2) DEFAULT NULL COMMENT 'Сумма контрактов в работе',
  `expectedPayments` decimal(15,2) DEFAULT NULL COMMENT 'Ожидаемые поступления',
  `sumInvoiced` decimal(15,2) DEFAULT NULL COMMENT 'Сумма выставленных счетов',
  `totalBillPaid` decimal(15,2) DEFAULT NULL COMMENT 'Сумма оплаченых выставленных счетов',
  `sumPaidBills` decimal(15,2) DEFAULT NULL COMMENT 'Сумма оплаченых счетов',
  `payrollFound` decimal(15,2) NOT NULL COMMENT 'Зарплатный фонд',
  `salaryPaid` decimal(15,2) NOT NULL COMMENT 'Выплачено зарплаты',
  `salaryArrears` decimal(15,2) DEFAULT NULL COMMENT 'Задолжность по зарплате',
  `sumBillsForAprproval` decimal(15,2) DEFAULT NULL COMMENT 'Сумма счетов на согласование',
  `sumBillsInAprproval` decimal(15,2) DEFAULT NULL COMMENT 'Сумма согласованных счетов',
  `sumFinanceialOnApp` decimal(15,2) DEFAULT NULL COMMENT 'Сумма фин. заявок на утверждении',
  `sumFinanceialApp` decimal(15,2) DEFAULT NULL COMMENT 'Сумма утвержденных финансовых заявок',
  `sumPaidApp` decimal(15,2) DEFAULT NULL COMMENT 'Сумма оплаченных финансовых  заявок',
  `sumTaxPayments` decimal(15,2) DEFAULT NULL COMMENT 'Сумма налоговых платежей',
  `sumTaxDebt` decimal(15,2) DEFAULT NULL COMMENT 'Сумма налоговой задолжности',
  `materialsCosts` decimal(15,2) DEFAULT NULL COMMENT 'Стоимость списанных материалов',
  `numberComments` int DEFAULT NULL COMMENT 'Колличество комментариев оставленных за день',
  `completedTasks` int DEFAULT NULL COMMENT 'Колличество выполненых задач',
  `usersInCompany` int DEFAULT NULL COMMENT 'Сотрудников в компании',
  `dateTime` datetime DEFAULT NULL COMMENT 'Дата и время',
  PRIMARY KEY (`id`),
  KEY `newProjects` (`newProjects`),
  KEY `completedProjects` (`completedProjects`),
  KEY `projectsWork` (`projectsWork`),
  KEY `emergencyTasks` (`emergencyTasks`),
  KEY `sumAllProjects` (`sumAllProjects`),
  KEY `sumComplProjects` (`sumComplProjects`),
  KEY `sumContractsWork` (`sumContractsWork`),
  KEY `expectedPayments` (`expectedPayments`),
  KEY `sumInvoiced` (`sumInvoiced`),
  KEY `totalBillPaid` (`totalBillPaid`),
  KEY `sumPaidBills` (`sumPaidBills`),
  KEY `payrollFound` (`payrollFound`),
  KEY `salaryPaid` (`salaryPaid`),
  KEY `salaryArrears` (`salaryArrears`),
  KEY `sumBillsForAprproval` (`sumBillsForAprproval`),
  KEY `sumBillsInAprproval` (`sumBillsInAprproval`),
  KEY `sumFinanceialOnApp` (`sumFinanceialOnApp`),
  KEY `sumFinanceialApp` (`sumFinanceialApp`),
  KEY `sumPaidApp` (`sumPaidApp`),
  KEY `sumTaxPayments` (`sumTaxPayments`),
  KEY `sumTaxDebt` (`sumTaxDebt`),
  KEY `materialsCosts` (`materialsCosts`),
  KEY `numberComments` (`numberComments`),
  KEY `completedTasks` (`completedTasks`),
  KEY `usersInCompany` (`usersInCompany`),
  KEY `dateTime` (`dateTime`)
) ENGINE=InnoDB AUTO_INCREMENT=22442 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_dailyAnalyticsProjects`
--

DROP TABLE IF EXISTS `crm_dailyAnalyticsProjects`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_dailyAnalyticsProjects` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'id',
  `projectId` int DEFAULT NULL COMMENT 'Внутренний id проекта',
  `sumEstimate` decimal(15,2) DEFAULT NULL COMMENT 'Сметная стоимость',
  `sumPaidApp` decimal(15,2) DEFAULT NULL COMMENT 'Расходы наличных средств',
  `sumPaidBills` decimal(15,2) DEFAULT NULL COMMENT 'Расходы по оплате счетов',
  `materialsCosts` decimal(10,2) DEFAULT NULL COMMENT 'Стоимость материалов',
  `installationCost` decimal(10,2) DEFAULT NULL COMMENT 'Стоимость работ',
  `operatingExpenses` decimal(15,2) DEFAULT NULL COMMENT 'Операционные расходы',
  `profit` decimal(15,2) NOT NULL COMMENT 'Профит',
  `marginaliti` decimal(5,2) DEFAULT NULL COMMENT 'Маржинальность',
  `activDays` int DEFAULT NULL COMMENT 'Активных дней',
  `numActPrj` int DEFAULT NULL COMMENT 'Параллельно активных задач',
  `dateTime` datetime NOT NULL COMMENT 'Дата и время',
  PRIMARY KEY (`id`),
  KEY `projectId` (`projectId`),
  KEY `sumEstimate` (`sumEstimate`),
  KEY `sumPaidApp` (`sumPaidApp`),
  KEY `sumPaidBills` (`sumPaidBills`),
  KEY `materialsCosts` (`materialsCosts`),
  KEY `installationCost` (`installationCost`),
  KEY `operatingExpenses` (`operatingExpenses`),
  KEY `profit` (`profit`),
  KEY `marginaliti` (`marginaliti`),
  KEY `activDays` (`activDays`),
  KEY `numActPrj` (`numActPrj`),
  KEY `dateTime` (`dateTime`),
  CONSTRAINT `crm_dailyAnalyticsProjects_ibfk_1` FOREIGN KEY (`projectId`) REFERENCES `crm_projects` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=62052 DEFAULT CHARSET=utf8mb3 COMMENT='Финансовые показатели проекта';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_delegate`
--

DROP TABLE IF EXISTS `crm_delegate`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_delegate` (
  `id` int NOT NULL AUTO_INCREMENT,
  `taskId` int DEFAULT NULL COMMENT 'ID операции',
  `userId` int DEFAULT NULL COMMENT 'ID доверенного лица',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `crm_delegate_ibfk_1` (`taskId`),
  CONSTRAINT `crm_delegate_ibfk_2` FOREIGN KEY (`userId`) REFERENCES `crm_user` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=301 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_delegateType`
--

DROP TABLE IF EXISTS `crm_delegateType`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_delegateType` (
  `id` int NOT NULL AUTO_INCREMENT,
  `title` varchar(50) NOT NULL,
  `info` varchar(255) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `title` (`title`),
  KEY `info` (`info`)
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_docTemplates`
--

DROP TABLE IF EXISTS `crm_docTemplates`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_docTemplates` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(255) DEFAULT NULL COMMENT 'Название шаблона',
  `fileName` varchar(255) DEFAULT NULL COMMENT 'Имя файла с расширением',
  `userId` int DEFAULT NULL COMMENT 'Идентификатор пользователя',
  `created` datetime DEFAULT NULL COMMENT 'Время загрузки шаблона',
  `updated` datetime DEFAULT NULL COMMENT 'Время удаления шаблона',
  `type` int NOT NULL COMMENT 'Тип документа',
  `status` int DEFAULT NULL COMMENT 'Статус шаблона',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `type` (`type`),
  KEY `name` (`name`),
  KEY `fileName` (`fileName`),
  KEY `created` (`created`),
  KEY `updated` (`updated`),
  KEY `status` (`status`),
  CONSTRAINT `crm_docTemplates_ibfk_1` FOREIGN KEY (`type`) REFERENCES `crm_docTemplatesType` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=235 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_docTemplatesType`
--

DROP TABLE IF EXISTS `crm_docTemplatesType`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_docTemplatesType` (
  `id` int NOT NULL AUTO_INCREMENT,
  `typeName` varchar(255) NOT NULL COMMENT 'Название типа',
  `isDeleted` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `typeName` (`typeName`),
  KEY `isDeleted` (`isDeleted`)
) ENGINE=InnoDB AUTO_INCREMENT=7 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_documents`
--

DROP TABLE IF EXISTS `crm_documents`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_documents` (
  `id` int NOT NULL AUTO_INCREMENT,
  `projectId` int DEFAULT NULL COMMENT 'Идентификатор проекта',
  `userId` int DEFAULT NULL COMMENT 'Идентификатор пользователя',
  `deleteUserId` int DEFAULT NULL,
  `typeFile` int NOT NULL,
  `docName` varchar(255) DEFAULT NULL COMMENT 'Название документа',
  `fileName` varchar(255) DEFAULT NULL COMMENT 'Имя файла на сервере с расширением',
  `content` longtext NOT NULL,
  `noticeDocument` text NOT NULL,
  `created` datetime DEFAULT NULL COMMENT 'Время создания документа',
  `updated` datetime DEFAULT NULL COMMENT 'Время изменения документа',
  `status` int DEFAULT NULL COMMENT 'Статус документа',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `projectId` (`projectId`),
  KEY `deleteUserId` (`deleteUserId`),
  KEY `typeFile` (`typeFile`),
  KEY `docName` (`docName`),
  KEY `fileName` (`fileName`),
  KEY `content` (`content`(255)),
  KEY `noticeDocument` (`noticeDocument`(255)),
  KEY `created` (`created`),
  KEY `updated` (`updated`),
  KEY `status` (`status`)
) ENGINE=InnoDB AUTO_INCREMENT=19357 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_documentsTypes`
--

DROP TABLE IF EXISTS `crm_documentsTypes`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_documentsTypes` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `type` varchar(255) NOT NULL COMMENT 'Тип файла',
  PRIMARY KEY (`id`),
  KEY `type` (`type`)
) ENGINE=InnoDB AUTO_INCREMENT=21 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_financialAccountings`
--

DROP TABLE IF EXISTS `crm_financialAccountings`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_financialAccountings` (
  `id` int NOT NULL AUTO_INCREMENT,
  `expenseId` int NOT NULL COMMENT 'ID заявки',
  `accounterId` int NOT NULL COMMENT 'ID потратившего сумму',
  `accountingDate` datetime NOT NULL COMMENT 'дата отчета',
  `sum` decimal(15,2) NOT NULL COMMENT 'сумма',
  `comment` text NOT NULL COMMENT 'комментарий',
  `projectId` int DEFAULT NULL,
  `externalExpenseId` int DEFAULT NULL COMMENT 'id заявки по которой были выплаты',
  PRIMARY KEY (`id`),
  KEY `projectId` (`projectId`),
  KEY `expenseId` (`expenseId`),
  KEY `accounterId` (`accounterId`),
  KEY `accountingDate` (`accountingDate`),
  KEY `sum` (`sum`),
  KEY `comment` (`comment`(255)),
  KEY `externalExpenseId` (`externalExpenseId`)
) ENGINE=InnoDB AUTO_INCREMENT=3102 DEFAULT CHARSET=utf8mb3 COMMENT='Выплаты (под отчет)';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_financialCategories`
--

DROP TABLE IF EXISTS `crm_financialCategories`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_financialCategories` (
  `id` int NOT NULL AUTO_INCREMENT,
  `title` varchar(255) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `title` (`title`)
) ENGINE=InnoDB AUTO_INCREMENT=15 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_financialDeliveries`
--

DROP TABLE IF EXISTS `crm_financialDeliveries`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_financialDeliveries` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `expenseId` int NOT NULL COMMENT 'Заявка',
  `deliverId` int NOT NULL COMMENT 'Выплатил',
  `deliveryDate` datetime NOT NULL COMMENT 'Дата',
  `sum` decimal(15,2) NOT NULL COMMENT 'Сумма',
  `comment` text COMMENT 'Комментарий',
  `status` int NOT NULL DEFAULT '1' COMMENT 'Статус',
  PRIMARY KEY (`id`),
  KEY `expenseId` (`expenseId`),
  KEY `deliverId` (`deliverId`),
  KEY `deliveryDate` (`deliveryDate`),
  KEY `sum` (`sum`),
  KEY `comment` (`comment`(255)),
  KEY `status` (`status`),
  CONSTRAINT `crm_financialDeliveries_ibfk_1` FOREIGN KEY (`expenseId`) REFERENCES `crm_financialExpenses` (`id`),
  CONSTRAINT `crm_financialDeliveries_ibfk_2` FOREIGN KEY (`deliverId`) REFERENCES `crm_user` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=9637 DEFAULT CHARSET=utf8mb3 COMMENT='Выданные средства';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_financialExpenses`
--

DROP TABLE IF EXISTS `crm_financialExpenses`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_financialExpenses` (
  `id` int NOT NULL AUTO_INCREMENT,
  `priority` int NOT NULL DEFAULT '2' COMMENT 'Приоритет',
  `projectId` int DEFAULT NULL COMMENT 'ID проекта',
  `recordedId` varchar(5) DEFAULT NULL COMMENT 'ID пользователя',
  `workId` int DEFAULT NULL COMMENT '	id contractorWork	',
  `type` int DEFAULT NULL COMMENT 'Тип заявки',
  `category` int NOT NULL DEFAULT '0',
  `sum` decimal(15,2) DEFAULT NULL COMMENT 'Сумма',
  `comment` text COMMENT 'Комментарий',
  `status` int DEFAULT NULL COMMENT 'Статус заявки',
  `cancelComment` text,
  `new` int NOT NULL DEFAULT '0',
  `newPayment` int NOT NULL DEFAULT '0',
  `newDelivery` int NOT NULL DEFAULT '0',
  `accounting` int NOT NULL DEFAULT '0' COMMENT 'Под отчет',
  `created` datetime DEFAULT NULL COMMENT 'Создан',
  `updated` timestamp NULL DEFAULT NULL COMMENT 'Обновлён',
  `wage` tinyint(1) NOT NULL DEFAULT '0',
  `wageMonth` varchar(7) DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `projectId` (`projectId`),
  KEY `status` (`status`),
  KEY `category` (`category`),
  KEY `priority` (`priority`),
  KEY `recordedId` (`recordedId`),
  KEY `workId` (`workId`),
  KEY `type` (`type`),
  KEY `sum` (`sum`),
  KEY `comment` (`comment`(255)),
  KEY `cancelComment` (`cancelComment`(255)),
  KEY `new` (`new`),
  KEY `newPayment` (`newPayment`),
  KEY `newDelivery` (`newDelivery`),
  KEY `accounting` (`accounting`),
  KEY `created` (`created`),
  KEY `updated` (`updated`),
  KEY `wage` (`wage`),
  KEY `wageMonth` (`wageMonth`),
  CONSTRAINT `crm_financialExpenses_ibfk_1` FOREIGN KEY (`status`) REFERENCES `crm_financialStatuses` (`id`),
  CONSTRAINT `crm_financialExpenses_ibfk_2` FOREIGN KEY (`category`) REFERENCES `crm_financialCategories` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=7912 DEFAULT CHARSET=utf8mb3 COMMENT='Заявки на наличку';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_financialPayments`
--

DROP TABLE IF EXISTS `crm_financialPayments`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_financialPayments` (
  `id` int NOT NULL AUTO_INCREMENT,
  `expenseId` int NOT NULL COMMENT 'ID заявки',
  `performerId` int NOT NULL COMMENT 'согласовал ',
  `performDate` datetime NOT NULL COMMENT 'дата согласования',
  `sum` decimal(15,2) NOT NULL COMMENT 'сумма',
  `comment` text NOT NULL COMMENT 'комментарий',
  `status` int NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`),
  KEY `expenseId` (`expenseId`),
  KEY `performerId` (`performerId`),
  KEY `performDate` (`performDate`),
  KEY `sum` (`sum`),
  KEY `comment` (`comment`(255)),
  KEY `status` (`status`),
  CONSTRAINT `crm_financialPayments_ibfk_1` FOREIGN KEY (`expenseId`) REFERENCES `crm_financialExpenses` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `crm_financialPayments_ibfk_2` FOREIGN KEY (`performerId`) REFERENCES `crm_user` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=7766 DEFAULT CHARSET=utf8mb3 COMMENT='Согласованная сумма';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_financialStatuses`
--

DROP TABLE IF EXISTS `crm_financialStatuses`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_financialStatuses` (
  `id` int NOT NULL AUTO_INCREMENT,
  `description` varchar(255) NOT NULL,
  `class` varchar(50) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `description` (`description`),
  KEY `class` (`class`)
) ENGINE=InnoDB AUTO_INCREMENT=10 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_history`
--

DROP TABLE IF EXISTS `crm_history`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_history` (
  `id` int NOT NULL AUTO_INCREMENT,
  `type` int NOT NULL DEFAULT '1',
  `projectId` int NOT NULL,
  `userId` int NOT NULL COMMENT 'Сделал изменения',
  `process` varchar(250) NOT NULL COMMENT 'Процесс',
  `oldValue` text COMMENT 'Старое значение',
  `newValue` text COMMENT 'Новое значение',
  `documentId` int DEFAULT NULL,
  `datetime` datetime NOT NULL COMMENT 'Время',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `projectId` (`projectId`),
  KEY `type` (`type`),
  KEY `process` (`process`),
  KEY `oldValue` (`oldValue`(255)),
  KEY `newValue` (`newValue`(255)),
  KEY `documentId` (`documentId`),
  KEY `datetime` (`datetime`)
) ENGINE=InnoDB AUTO_INCREMENT=138451 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_historyAccess`
--

DROP TABLE IF EXISTS `crm_historyAccess`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_historyAccess` (
  `id` int NOT NULL AUTO_INCREMENT,
  `type` int NOT NULL,
  `role` int DEFAULT NULL,
  `userId` int DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `type` (`type`),
  KEY `role` (`role`)
) ENGINE=InnoDB AUTO_INCREMENT=72 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_importSmeta`
--

DROP TABLE IF EXISTS `crm_importSmeta`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_importSmeta` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(150) NOT NULL,
  `unit` varchar(7) NOT NULL,
  `amount` decimal(5,2) NOT NULL,
  `price` decimal(9,2) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `name` (`name`),
  KEY `unit` (`unit`),
  KEY `amount` (`amount`),
  KEY `price` (`price`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_invoice`
--

DROP TABLE IF EXISTS `crm_invoice`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_invoice` (
  `id` int NOT NULL AUTO_INCREMENT,
  `documentId` int DEFAULT NULL COMMENT 'ID проекта',
  `contragentId` int DEFAULT NULL COMMENT 'ID пользователя',
  `intent` varchar(255) DEFAULT NULL COMMENT 'Цель',
  `account` varchar(50) DEFAULT NULL COMMENT 'Номер счета',
  `date` date DEFAULT NULL COMMENT 'Дата счета',
  `contact` varchar(255) DEFAULT NULL COMMENT 'Контакты',
  `amount` float(10,2) DEFAULT NULL COMMENT 'Сумма счета',
  `created` datetime DEFAULT NULL COMMENT 'Создан',
  `updated` timestamp NULL DEFAULT NULL COMMENT 'Обновлён',
  PRIMARY KEY (`id`),
  KEY `documentId` (`documentId`),
  KEY `contragentId` (`contragentId`),
  KEY `intent` (`intent`),
  KEY `account` (`account`),
  KEY `date` (`date`),
  KEY `contact` (`contact`),
  KEY `amount` (`amount`),
  KEY `created` (`created`),
  KEY `updated` (`updated`)
) ENGINE=InnoDB AUTO_INCREMENT=264 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_letterTemplates`
--

DROP TABLE IF EXISTS `crm_letterTemplates`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_letterTemplates` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `type` int NOT NULL COMMENT 'Тип письма',
  `file` varchar(255) NOT NULL COMMENT 'Файл',
  `uploadName` varchar(255) NOT NULL COMMENT 'Имя на сервере',
  `userId` int NOT NULL COMMENT 'Загрузил',
  `status` int NOT NULL DEFAULT '1' COMMENT 'Статус',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `type` (`type`),
  KEY `file` (`file`),
  KEY `uploadName` (`uploadName`),
  KEY `status` (`status`)
) ENGINE=InnoDB AUTO_INCREMENT=103 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_mail`
--

DROP TABLE IF EXISTS `crm_mail`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_mail` (
  `id` int NOT NULL AUTO_INCREMENT,
  `email` varchar(250) NOT NULL COMMENT 'Адрес получателя',
  `setFrom` int DEFAULT NULL,
  `subject` varchar(250) NOT NULL COMMENT 'Темы',
  `letter` text COMMENT 'Текст письма',
  `createdAt` varchar(250) NOT NULL COMMENT 'Время',
  `status` int NOT NULL COMMENT 'Статус',
  PRIMARY KEY (`id`),
  KEY `email` (`email`),
  KEY `subject` (`subject`),
  KEY `letter` (`letter`(255)),
  KEY `createdAt` (`createdAt`),
  KEY `status` (`status`)
) ENGINE=InnoDB AUTO_INCREMENT=14467 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_map_addresses`
--

DROP TABLE IF EXISTS `crm_map_addresses`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_map_addresses` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `lineId` int unsigned NOT NULL DEFAULT '0',
  `city` varchar(255) NOT NULL DEFAULT '',
  `street` varchar(255) NOT NULL DEFAULT '',
  `streetType` int NOT NULL DEFAULT '0',
  `house` varchar(255) NOT NULL DEFAULT '',
  `housing` varchar(255) NOT NULL DEFAULT '',
  `building` varchar(255) NOT NULL DEFAULT '',
  `buildingType` int NOT NULL DEFAULT '0',
  `buildingNumber` varchar(255) NOT NULL DEFAULT '',
  `status` int NOT NULL DEFAULT '1',
  PRIMARY KEY (`id`),
  KEY `lineId` (`lineId`),
  KEY `city` (`city`),
  KEY `street` (`street`),
  KEY `streetType` (`streetType`),
  KEY `house` (`house`),
  KEY `housing` (`housing`),
  KEY `building` (`building`),
  KEY `buildingType` (`buildingType`),
  KEY `buildingNumber` (`buildingNumber`),
  KEY `status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_map_connections`
--

DROP TABLE IF EXISTS `crm_map_connections`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_map_connections` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `markerId` int unsigned NOT NULL,
  `lineId` int unsigned NOT NULL,
  PRIMARY KEY (`id`),
  KEY `markerId` (`markerId`),
  KEY `lineId` (`lineId`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_map_fibers`
--

DROP TABLE IF EXISTS `crm_map_fibers`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_map_fibers` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `moduleId` int unsigned NOT NULL DEFAULT '0',
  `lineId` int unsigned NOT NULL,
  `colorName` varchar(255) NOT NULL DEFAULT '',
  `status` int NOT NULL DEFAULT '1',
  PRIMARY KEY (`id`),
  KEY `moduleId` (`moduleId`),
  KEY `lineId` (`lineId`),
  KEY `colorName` (`colorName`),
  KEY `status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_map_fibersConnections`
--

DROP TABLE IF EXISTS `crm_map_fibersConnections`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_map_fibersConnections` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `markerId` int unsigned NOT NULL,
  `fiberId1` int unsigned NOT NULL,
  `fiberId1connection` int unsigned NOT NULL DEFAULT '0',
  `fiberId2` int unsigned NOT NULL,
  PRIMARY KEY (`id`),
  KEY `markerId` (`markerId`),
  KEY `fiberId1` (`fiberId1`),
  KEY `fiberId1connection` (`fiberId1connection`),
  KEY `fiberId2` (`fiberId2`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_map_lines`
--

DROP TABLE IF EXISTS `crm_map_lines`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_map_lines` (
  `id` int NOT NULL AUTO_INCREMENT,
  `projectId` int NOT NULL,
  `name` varchar(255) NOT NULL,
  `color` varchar(7) NOT NULL,
  `coords` text NOT NULL,
  `fibersCount` int NOT NULL DEFAULT '0',
  `userId` int NOT NULL,
  `comment` varchar(255) DEFAULT NULL,
  `status` int NOT NULL DEFAULT '1',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `projectId` (`projectId`),
  KEY `name` (`name`),
  KEY `color` (`color`),
  KEY `coords` (`coords`(255)),
  KEY `fibersCount` (`fibersCount`),
  KEY `comment` (`comment`),
  KEY `status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_map_markers`
--

DROP TABLE IF EXISTS `crm_map_markers`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_map_markers` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `projectId` int NOT NULL,
  `userId` int NOT NULL DEFAULT '1',
  `operatorId` int NOT NULL DEFAULT '0',
  `coords` varchar(255) NOT NULL,
  `comment` varchar(255) NOT NULL,
  `city` varchar(255) NOT NULL,
  `street` varchar(255) NOT NULL,
  `streetType` int NOT NULL DEFAULT '0',
  `house` varchar(255) DEFAULT NULL,
  `housing` varchar(255) NOT NULL DEFAULT '',
  `structure` varchar(255) DEFAULT NULL,
  `building` int NOT NULL DEFAULT '0',
  `buildingNum` varchar(255) DEFAULT NULL,
  `status` int NOT NULL DEFAULT '1',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `projectId` (`projectId`),
  KEY `operatorId` (`operatorId`),
  KEY `coords` (`coords`),
  KEY `comment` (`comment`),
  KEY `city` (`city`),
  KEY `street` (`street`),
  KEY `streetType` (`streetType`),
  KEY `house` (`house`),
  KEY `housing` (`housing`),
  KEY `structure` (`structure`),
  KEY `building` (`building`),
  KEY `buildingNum` (`buildingNum`),
  KEY `status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_map_modules`
--

DROP TABLE IF EXISTS `crm_map_modules`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_map_modules` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `lineId` int unsigned NOT NULL DEFAULT '0',
  `colorName` varchar(255) NOT NULL,
  `status` int NOT NULL DEFAULT '1',
  PRIMARY KEY (`id`),
  KEY `lineId` (`lineId`),
  KEY `colorName` (`colorName`),
  KEY `status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_map_notes`
--

DROP TABLE IF EXISTS `crm_map_notes`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_map_notes` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `coords` text NOT NULL,
  `userId` int unsigned NOT NULL DEFAULT '0',
  `content` text NOT NULL,
  `private` tinyint unsigned NOT NULL DEFAULT '1',
  `status` int NOT NULL DEFAULT '1',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `coords` (`coords`(255)),
  KEY `content` (`content`(255)),
  KEY `private` (`private`),
  KEY `status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_map_operators`
--

DROP TABLE IF EXISTS `crm_map_operators`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_map_operators` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `name` varchar(255) NOT NULL,
  `color` varchar(7) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `name` (`name`),
  KEY `color` (`color`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_map_templates`
--

DROP TABLE IF EXISTS `crm_map_templates`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_map_templates` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `name` varchar(255) NOT NULL,
  `fibersCount` int unsigned NOT NULL,
  `modulesCount` int unsigned NOT NULL,
  `jsonModules` text NOT NULL,
  `jsonFibers` text NOT NULL,
  PRIMARY KEY (`id`),
  KEY `name` (`name`),
  KEY `fibersCount` (`fibersCount`),
  KEY `modulesCount` (`modulesCount`),
  KEY `jsonModules` (`jsonModules`(255)),
  KEY `jsonFibers` (`jsonFibers`(255))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_materialCategory`
--

DROP TABLE IF EXISTS `crm_materialCategory`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_materialCategory` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(255) DEFAULT NULL COMMENT 'Название категории',
  `parentId` int DEFAULT NULL COMMENT 'Родитель',
  `hasChildren` int DEFAULT NULL COMMENT 'Наличие детей',
  PRIMARY KEY (`id`),
  KEY `name` (`name`),
  KEY `parentId` (`parentId`),
  KEY `hasChildren` (`hasChildren`)
) ENGINE=InnoDB AUTO_INCREMENT=100 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_materials`
--

DROP TABLE IF EXISTS `crm_materials`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_materials` (
  `id` int NOT NULL AUTO_INCREMENT,
  `materialName` varchar(250) DEFAULT NULL COMMENT 'Название материала',
  `measure` varchar(50) DEFAULT NULL COMMENT 'Единица измерения',
  `materialCode` varchar(50) NOT NULL,
  `price` decimal(10,2) NOT NULL,
  `usd` decimal(10,2) NOT NULL DEFAULT '0.00',
  `categoryId` int NOT NULL,
  `createUserId` int DEFAULT NULL COMMENT 'Создал',
  `deleteUserId` int DEFAULT NULL COMMENT 'Удалил',
  `status` int DEFAULT NULL COMMENT 'Статус материала',
  `created` datetime DEFAULT NULL COMMENT 'Время создания материала',
  `updated` datetime DEFAULT NULL COMMENT 'Время изменения материала',
  PRIMARY KEY (`id`),
  KEY `categoryId` (`categoryId`),
  KEY `materialName` (`materialName`),
  KEY `measure` (`measure`),
  KEY `materialCode` (`materialCode`),
  KEY `price` (`price`),
  KEY `usd` (`usd`),
  KEY `createUserId` (`createUserId`),
  KEY `deleteUserId` (`deleteUserId`),
  KEY `status` (`status`),
  KEY `created` (`created`),
  KEY `updated` (`updated`),
  CONSTRAINT `crm_materials_ibfk_1` FOREIGN KEY (`categoryId`) REFERENCES `crm_materialCategory` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=689 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_materialsCableExt`
--

DROP TABLE IF EXISTS `crm_materialsCableExt`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_materialsCableExt` (
  `id` int NOT NULL AUTO_INCREMENT,
  `materialId` int NOT NULL,
  `qrCode` varchar(255) NOT NULL,
  `length` decimal(10,2) NOT NULL,
  `photo` varchar(255) DEFAULT NULL,
  `drumNumber` varchar(255) DEFAULT NULL,
  `passportNumber` varchar(255) DEFAULT NULL,
  `projectId` int DEFAULT NULL,
  `reservedLength` double DEFAULT NULL,
  `reservedUntil` date DEFAULT NULL,
  `userId` int DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `unique_qrCode` (`qrCode`),
  KEY `materialId` (`materialId`),
  CONSTRAINT `crm_materialsCableExt_ibfk_1` FOREIGN KEY (`materialId`) REFERENCES `crm_materials` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=24 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_materialsExpenses`
--

DROP TABLE IF EXISTS `crm_materialsExpenses`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_materialsExpenses` (
  `id` int NOT NULL AUTO_INCREMENT,
  `projectId` int DEFAULT NULL COMMENT 'ID проекта',
  `recordedId` int DEFAULT NULL COMMENT 'ID пользователя',
  `materials` int DEFAULT NULL COMMENT 'Материал',
  `quantity` float DEFAULT NULL COMMENT 'Количество',
  `savedCost` decimal(12,2) NOT NULL DEFAULT '0.00',
  `status` int DEFAULT NULL COMMENT 'Статус',
  `created` datetime DEFAULT NULL COMMENT 'Создан',
  `updated` timestamp NULL DEFAULT NULL COMMENT 'Обновлён',
  PRIMARY KEY (`id`),
  KEY `projectId` (`projectId`),
  KEY `materials` (`materials`),
  KEY `recordedId` (`recordedId`),
  KEY `quantity` (`quantity`),
  KEY `savedCost` (`savedCost`),
  KEY `status` (`status`),
  KEY `created` (`created`),
  KEY `updated` (`updated`),
  CONSTRAINT `crm_materialsExpenses_ibfk_1` FOREIGN KEY (`materials`) REFERENCES `crm_materials` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `crm_materialsExpenses_ibfk_2` FOREIGN KEY (`projectId`) REFERENCES `crm_projects` (`id`),
  CONSTRAINT `crm_materialsExpenses_ibfk_3` FOREIGN KEY (`recordedId`) REFERENCES `crm_user` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=4682 DEFAULT CHARSET=utf8mb3 COMMENT='Списание материалов на проект';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_merges`
--

DROP TABLE IF EXISTS `crm_merges`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_merges` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `project1` int unsigned NOT NULL,
  `project2` int unsigned NOT NULL,
  PRIMARY KEY (`id`),
  KEY `project1` (`project1`),
  KEY `project2` (`project2`)
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_messageHasMail`
--

DROP TABLE IF EXISTS `crm_messageHasMail`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_messageHasMail` (
  `id` int NOT NULL AUTO_INCREMENT,
  `messageId` int NOT NULL COMMENT 'ID сообщения',
  PRIMARY KEY (`id`),
  KEY `messageId` (`messageId`)
) ENGINE=InnoDB AUTO_INCREMENT=14927 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_messenger`
--

DROP TABLE IF EXISTS `crm_messenger`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_messenger` (
  `id` int NOT NULL AUTO_INCREMENT,
  `senderId` int NOT NULL COMMENT 'Отправитель',
  `recipientId` int NOT NULL COMMENT 'Отправитель',
  `message` text NOT NULL COMMENT 'Сообщение',
  `statusSender` int DEFAULT NULL COMMENT 'Статус у отправителя',
  `statusRecipient` int DEFAULT NULL COMMENT 'Статус у получателя',
  `new` int DEFAULT NULL COMMENT 'Новое сообщение',
  `datetimeRead` datetime DEFAULT NULL COMMENT 'Дата прочтения',
  `created` datetime NOT NULL COMMENT 'Дата отправки',
  PRIMARY KEY (`id`),
  KEY `senderId` (`senderId`),
  KEY `recipientId` (`recipientId`),
  KEY `message` (`message`(255)),
  KEY `statusSender` (`statusSender`),
  KEY `statusRecipient` (`statusRecipient`),
  KEY `new` (`new`),
  KEY `datetimeRead` (`datetimeRead`),
  KEY `created` (`created`)
) ENGINE=InnoDB AUTO_INCREMENT=16794 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_messengerAttachments`
--

DROP TABLE IF EXISTS `crm_messengerAttachments`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_messengerAttachments` (
  `id` int NOT NULL AUTO_INCREMENT,
  `messageId` int NOT NULL COMMENT 'ID сообщения',
  `filename` varchar(255) NOT NULL COMMENT 'Имя файла',
  `filenameServer` varchar(255) NOT NULL COMMENT 'Имя файла на сервере',
  `datetime` datetime NOT NULL COMMENT 'Время добавления',
  `active` int DEFAULT NULL COMMENT 'Активность',
  PRIMARY KEY (`id`),
  KEY `messageId` (`messageId`),
  KEY `filename` (`filename`),
  KEY `filenameServer` (`filenameServer`),
  KEY `datetime` (`datetime`),
  KEY `active` (`active`)
) ENGINE=InnoDB AUTO_INCREMENT=93 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_moscoin`
--

DROP TABLE IF EXISTS `crm_moscoin`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_moscoin` (
  `id` int NOT NULL AUTO_INCREMENT,
  `userId` int NOT NULL,
  `optionId` int DEFAULT NULL,
  `taskId` int NOT NULL,
  `statusId` int NOT NULL,
  `type` int NOT NULL,
  `coin` decimal(5,2) NOT NULL,
  `dateTime` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `taskId` (`taskId`),
  KEY `statusId` (`statusId`),
  KEY `optionId` (`optionId`),
  KEY `type` (`type`),
  KEY `coin` (`coin`),
  KEY `dateTime` (`dateTime`),
  CONSTRAINT `crm_moscoin_ibfk_1` FOREIGN KEY (`userId`) REFERENCES `crm_user` (`id`),
  CONSTRAINT `crm_moscoin_ibfk_2` FOREIGN KEY (`taskId`) REFERENCES `crm_projectsOptionsList` (`id`),
  CONSTRAINT `crm_moscoin_ibfk_3` FOREIGN KEY (`statusId`) REFERENCES `crm_projectsOptionStatuses` (`id`),
  CONSTRAINT `crm_moscoin_ibfk_4` FOREIGN KEY (`optionId`) REFERENCES `crm_projectsOptions` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=46049 DEFAULT CHARSET=utf8mb3 COMMENT='Москоин статистика';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_nonProjectTasks`
--

DROP TABLE IF EXISTS `crm_nonProjectTasks`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_nonProjectTasks` (
  `id` int NOT NULL AUTO_INCREMENT,
  `taskId` int NOT NULL COMMENT 'Номер задачи',
  `group` int NOT NULL COMMENT 'Группа',
  `title` varchar(40) NOT NULL COMMENT 'Наименование задачи',
  `moscoin` decimal(4,2) NOT NULL COMMENT 'moscoin',
  PRIMARY KEY (`id`),
  KEY `taskId` (`taskId`),
  KEY `group` (`group`),
  KEY `title` (`title`),
  KEY `moscoin` (`moscoin`)
) ENGINE=InnoDB AUTO_INCREMENT=15 DEFAULT CHARSET=utf8mb3 COMMENT='Не проектные задачи';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_notifications`
--

DROP TABLE IF EXISTS `crm_notifications`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_notifications` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `projectId` int DEFAULT NULL,
  `userId` int NOT NULL COMMENT 'Создал',
  `url` varchar(255) NOT NULL DEFAULT '' COMMENT 'Ссылка',
  `title` varchar(255) NOT NULL COMMENT 'Заголовок',
  `comment` text NOT NULL COMMENT 'Комментарий',
  `date` datetime NOT NULL COMMENT 'Дата напоминания',
  `new` int NOT NULL DEFAULT '1' COMMENT 'Новое',
  `repeated` int NOT NULL DEFAULT '0',
  `repeatDay` int NOT NULL DEFAULT '0',
  `repeatTime` time DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `projectId` (`projectId`),
  KEY `url` (`url`),
  KEY `title` (`title`),
  KEY `comment` (`comment`(255)),
  KEY `date` (`date`),
  KEY `new` (`new`),
  KEY `repeated` (`repeated`),
  KEY `repeatDay` (`repeatDay`),
  KEY `repeatTime` (`repeatTime`),
  CONSTRAINT `crm_notifications_ibfk_1` FOREIGN KEY (`projectId`) REFERENCES `crm_projects` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `crm_notifications_ibfk_2` FOREIGN KEY (`userId`) REFERENCES `crm_user` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2102 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_notificationsAi`
--

DROP TABLE IF EXISTS `crm_notificationsAi`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_notificationsAi` (
  `id` int NOT NULL,
  `projectId` int NOT NULL,
  `notificationsCommentsId` int NOT NULL,
  `commentAi` text NOT NULL,
  `dateTime` datetime NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_notificationsComments`
--

DROP TABLE IF EXISTS `crm_notificationsComments`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_notificationsComments` (
  `id` int NOT NULL AUTO_INCREMENT,
  `notificationId` int NOT NULL,
  `userId` int NOT NULL,
  `date` datetime NOT NULL,
  `comment` text NOT NULL,
  `undeleted` int NOT NULL DEFAULT '0',
  `autoAnswer` int DEFAULT NULL COMMENT 'Автоответ',
  `notificTaskId` int DEFAULT NULL COMMENT 'Напоминание из задачи	',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `notificationId` (`notificationId`),
  KEY `date` (`date`),
  KEY `comment` (`comment`(255)),
  KEY `undeleted` (`undeleted`),
  KEY `autoAnswer` (`autoAnswer`),
  KEY `notificTaskId` (`notificTaskId`),
  CONSTRAINT `crm_notificationsComments_ibfk_1` FOREIGN KEY (`notificationId`) REFERENCES `crm_notifications` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `crm_notificationsComments_ibfk_2` FOREIGN KEY (`userId`) REFERENCES `crm_user` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=78650 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_notificationsList`
--

DROP TABLE IF EXISTS `crm_notificationsList`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_notificationsList` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `notificationId` int unsigned NOT NULL,
  `userId` int NOT NULL,
  `new` tinyint unsigned NOT NULL DEFAULT '1',
  `message` int NOT NULL DEFAULT '0',
  `view` int NOT NULL DEFAULT '0',
  `repeated` int DEFAULT NULL,
  `repeatedDateTime` datetime NOT NULL,
  `observer` tinyint(1) NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`),
  KEY `notificationId` (`notificationId`),
  KEY `userId` (`userId`),
  KEY `new` (`new`),
  KEY `message` (`message`),
  KEY `view` (`view`),
  KEY `repeated` (`repeated`),
  KEY `repeatedDateTime` (`repeatedDateTime`),
  KEY `observer` (`observer`),
  KEY `idxNotificationUser` (`notificationId`,`userId`),
  CONSTRAINT `crm_notificationsList_ibfk_1` FOREIGN KEY (`userId`) REFERENCES `crm_user` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB AUTO_INCREMENT=19174 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_notificationsSounds`
--

DROP TABLE IF EXISTS `crm_notificationsSounds`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_notificationsSounds` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `name` varchar(255) NOT NULL,
  `fileName` varchar(255) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `name` (`name`),
  KEY `fileName` (`fileName`)
) ENGINE=InnoDB AUTO_INCREMENT=13 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_notificationsautoanswer`
--

DROP TABLE IF EXISTS `crm_notificationsautoanswer`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_notificationsautoanswer` (
  `id` int NOT NULL AUTO_INCREMENT,
  `message` text NOT NULL,
  PRIMARY KEY (`id`),
  KEY `message` (`message`(255))
) ENGINE=InnoDB AUTO_INCREMENT=17 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_offices`
--

DROP TABLE IF EXISTS `crm_offices`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_offices` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'id',
  `name` varchar(255) NOT NULL COMMENT 'Офис',
  PRIMARY KEY (`id`),
  KEY `name` (`name`)
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_offices_users`
--

DROP TABLE IF EXISTS `crm_offices_users`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_offices_users` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'id',
  `officeId` int NOT NULL COMMENT 'Офис',
  `userId` int NOT NULL COMMENT 'Сотрудник',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `officeId` (`officeId`)
) ENGINE=InnoDB AUTO_INCREMENT=449 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_onboardingSteps`
--

DROP TABLE IF EXISTS `crm_onboardingSteps`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_onboardingSteps` (
  `id` int NOT NULL AUTO_INCREMENT,
  `step` int NOT NULL,
  `selector` varchar(255) NOT NULL,
  `pageRoute` varchar(255) NOT NULL DEFAULT '',
  `title` varchar(255) NOT NULL,
  `description` text NOT NULL,
  `nextStep` int NOT NULL,
  `sortOrder` int NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=21 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_outfit`
--

DROP TABLE IF EXISTS `crm_outfit`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_outfit` (
  `id` int NOT NULL AUTO_INCREMENT,
  `num` int NOT NULL,
  `formenId` int NOT NULL,
  `brigade` varchar(255) NOT NULL,
  `works` varchar(255) NOT NULL,
  `start` datetime NOT NULL,
  `stop` datetime NOT NULL,
  `creator` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `num` (`num`),
  KEY `formenId` (`formenId`),
  KEY `brigade` (`brigade`),
  KEY `works` (`works`),
  KEY `start` (`start`),
  KEY `stop` (`stop`),
  KEY `creator` (`creator`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_outgoingNum`
--

DROP TABLE IF EXISTS `crm_outgoingNum`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_outgoingNum` (
  `id` int NOT NULL AUTO_INCREMENT,
  `num` varchar(7) NOT NULL COMMENT 'Исходящий номер',
  `toWhom` varchar(30) NOT NULL COMMENT 'Кому',
  `info` varchar(150) NOT NULL COMMENT 'Описание',
  `userId` int NOT NULL COMMENT 'Пользователь',
  `date` date NOT NULL COMMENT 'Дата',
  `status` int NOT NULL COMMENT 'Статус',
  PRIMARY KEY (`id`),
  KEY `num` (`num`),
  KEY `toWhom` (`toWhom`),
  KEY `info` (`info`),
  KEY `userId` (`userId`),
  KEY `date` (`date`),
  KEY `status` (`status`)
) ENGINE=InnoDB AUTO_INCREMENT=1905 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_outlay`
--

DROP TABLE IF EXISTS `crm_outlay`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_outlay` (
  `id` int NOT NULL AUTO_INCREMENT,
  `projectId` int DEFAULT NULL,
  `idocnumberi` text,
  `itypecommunicationi` text,
  `icompanynamei` text,
  `iincludingmaterialsi` text,
  `date` date DEFAULT NULL,
  `iareai` text,
  `iarea1i` text,
  `iarea2i` text,
  `inumm1i` float DEFAULT NULL,
  `inumm2i` float DEFAULT NULL,
  `inumm3i` float DEFAULT NULL,
  `inumm4i` float DEFAULT NULL,
  `inumm5i` float DEFAULT NULL,
  `inumm6i` float DEFAULT NULL,
  `inumm7i` float DEFAULT NULL,
  `inumm8i` float DEFAULT NULL,
  `inumm9i` float DEFAULT NULL,
  `iprice1i` float DEFAULT NULL,
  `iprice2i` float DEFAULT NULL,
  `iprice3i` float DEFAULT NULL,
  `iprice4i` float DEFAULT NULL,
  `iprice5i` float DEFAULT NULL,
  `iprice6i` float DEFAULT NULL,
  `iprice7i` float DEFAULT NULL,
  `iprice8i` float DEFAULT NULL,
  `iprice9i` float DEFAULT NULL,
  `ipost1i` float DEFAULT NULL,
  `inameinit1i` float DEFAULT NULL,
  `inameinit2i` float DEFAULT NULL,
  `isurnamei` float DEFAULT NULL,
  `ishrinkagecablei` float DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `projectId` (`projectId`),
  KEY `idocnumberi` (`idocnumberi`(255)),
  KEY `itypecommunicationi` (`itypecommunicationi`(255)),
  KEY `icompanynamei` (`icompanynamei`(255)),
  KEY `iincludingmaterialsi` (`iincludingmaterialsi`(255)),
  KEY `date` (`date`),
  KEY `iareai` (`iareai`(255)),
  KEY `iarea1i` (`iarea1i`(255)),
  KEY `iarea2i` (`iarea2i`(255)),
  KEY `inumm1i` (`inumm1i`),
  KEY `inumm2i` (`inumm2i`),
  KEY `inumm3i` (`inumm3i`),
  KEY `inumm4i` (`inumm4i`),
  KEY `inumm5i` (`inumm5i`),
  KEY `inumm6i` (`inumm6i`),
  KEY `inumm7i` (`inumm7i`),
  KEY `inumm8i` (`inumm8i`),
  KEY `inumm9i` (`inumm9i`),
  KEY `iprice1i` (`iprice1i`),
  KEY `iprice2i` (`iprice2i`),
  KEY `iprice3i` (`iprice3i`),
  KEY `iprice4i` (`iprice4i`),
  KEY `iprice5i` (`iprice5i`),
  KEY `iprice6i` (`iprice6i`),
  KEY `iprice7i` (`iprice7i`),
  KEY `iprice8i` (`iprice8i`),
  KEY `iprice9i` (`iprice9i`),
  KEY `ipost1i` (`ipost1i`),
  KEY `inameinit1i` (`inameinit1i`),
  KEY `inameinit2i` (`inameinit2i`),
  KEY `isurnamei` (`isurnamei`),
  KEY `ishrinkagecablei` (`ishrinkagecablei`)
) ENGINE=InnoDB AUTO_INCREMENT=57 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_pageVisits`
--

DROP TABLE IF EXISTS `crm_pageVisits`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_pageVisits` (
  `id` int NOT NULL AUTO_INCREMENT,
  `userId` int NOT NULL,
  `page` varchar(255) NOT NULL,
  `hits` int NOT NULL,
  `lastVisit` datetime NOT NULL,
  `totalTime` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `page` (`page`),
  KEY `hits` (`hits`),
  KEY `lastVisit` (`lastVisit`),
  KEY `totalTime` (`totalTime`)
) ENGINE=InnoDB AUTO_INCREMENT=44329 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_perPage`
--

DROP TABLE IF EXISTS `crm_perPage`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_perPage` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `userId` int unsigned NOT NULL,
  `projects` int unsigned NOT NULL DEFAULT '10',
  `clients` int unsigned NOT NULL DEFAULT '10',
  `users` int unsigned NOT NULL DEFAULT '10',
  `documents` int unsigned NOT NULL DEFAULT '10',
  `materials` int unsigned NOT NULL DEFAULT '10',
  `expenses` int unsigned NOT NULL DEFAULT '10',
  `accounts` int unsigned NOT NULL DEFAULT '10',
  `basket` int unsigned NOT NULL DEFAULT '10',
  `delegates` int unsigned NOT NULL DEFAULT '10',
  `templates` int unsigned NOT NULL DEFAULT '10',
  `materialsList` int unsigned NOT NULL DEFAULT '10',
  `fileTypes` int unsigned NOT NULL DEFAULT '10',
  `urlAccess` int unsigned NOT NULL DEFAULT '10',
  `roles` int unsigned NOT NULL DEFAULT '10',
  `announces` int unsigned NOT NULL DEFAULT '10',
  `services` int unsigned NOT NULL DEFAULT '10',
  `serviceCategories` int unsigned NOT NULL DEFAULT '10',
  `servicePricelist` int unsigned NOT NULL DEFAULT '10',
  `serviceMaterialTemplates` int unsigned NOT NULL DEFAULT '10',
  `techCenters` int unsigned NOT NULL DEFAULT '10',
  `banks` int unsigned NOT NULL DEFAULT '10',
  `projectsOptionsList` int unsigned NOT NULL DEFAULT '10',
  `projectsOptionStatuses` int unsigned NOT NULL DEFAULT '10',
  `projectsStreetTypes` int unsigned NOT NULL DEFAULT '10',
  `projectsTemplates` int unsigned NOT NULL DEFAULT '10',
  `notifications` int unsigned NOT NULL DEFAULT '10',
  `expensesPayments` int unsigned NOT NULL DEFAULT '10',
  `accountPayments` int unsigned NOT NULL DEFAULT '10',
  `expensesCategories` int unsigned NOT NULL DEFAULT '10',
  `accountsCategories` int unsigned NOT NULL DEFAULT '10',
  `coefficients` int unsigned NOT NULL DEFAULT '10',
  `alerts` int unsigned NOT NULL DEFAULT '10',
  `inputPayments` int unsigned NOT NULL DEFAULT '10',
  `CreateInputPayments` int unsigned NOT NULL DEFAULT '10',
  `SallaryPayments` int unsigned NOT NULL DEFAULT '10',
  `wiki` int unsigned NOT NULL DEFAULT '20',
  `StartedTask` int NOT NULL,
  `contractor` int NOT NULL,
  `freezeTask` int NOT NULL,
  `taskProject` int NOT NULL,
  `outgoingNum` int NOT NULL,
  `contractorWork` int NOT NULL,
  `contractorList` int NOT NULL,
  `nonProjectTask` int NOT NULL,
  `moscoin` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `projects` (`projects`),
  KEY `clients` (`clients`),
  KEY `users` (`users`),
  KEY `documents` (`documents`),
  KEY `materials` (`materials`),
  KEY `expenses` (`expenses`),
  KEY `accounts` (`accounts`),
  KEY `basket` (`basket`),
  KEY `delegates` (`delegates`),
  KEY `templates` (`templates`),
  KEY `materialsList` (`materialsList`),
  KEY `fileTypes` (`fileTypes`),
  KEY `urlAccess` (`urlAccess`),
  KEY `roles` (`roles`),
  KEY `announces` (`announces`),
  KEY `services` (`services`),
  KEY `serviceCategories` (`serviceCategories`),
  KEY `servicePricelist` (`servicePricelist`),
  KEY `serviceMaterialTemplates` (`serviceMaterialTemplates`),
  KEY `techCenters` (`techCenters`),
  KEY `banks` (`banks`),
  KEY `projectsOptionsList` (`projectsOptionsList`),
  KEY `projectsOptionStatuses` (`projectsOptionStatuses`),
  KEY `projectsStreetTypes` (`projectsStreetTypes`),
  KEY `projectsTemplates` (`projectsTemplates`),
  KEY `notifications` (`notifications`),
  KEY `expensesPayments` (`expensesPayments`),
  KEY `accountPayments` (`accountPayments`),
  KEY `expensesCategories` (`expensesCategories`),
  KEY `accountsCategories` (`accountsCategories`),
  KEY `coefficients` (`coefficients`),
  KEY `alerts` (`alerts`),
  KEY `inputPayments` (`inputPayments`),
  KEY `CreateInputPayments` (`CreateInputPayments`),
  KEY `SallaryPayments` (`SallaryPayments`),
  KEY `wiki` (`wiki`),
  KEY `StartedTask` (`StartedTask`),
  KEY `contractor` (`contractor`),
  KEY `freezeTask` (`freezeTask`),
  KEY `taskProject` (`taskProject`),
  KEY `outgoingNum` (`outgoingNum`),
  KEY `contractorWork` (`contractorWork`),
  KEY `contractorList` (`contractorList`),
  KEY `nonProjectTask` (`nonProjectTask`),
  KEY `moscoin` (`moscoin`)
) ENGINE=InnoDB AUTO_INCREMENT=82 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_productionCalendar`
--

DROP TABLE IF EXISTS `crm_productionCalendar`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_productionCalendar` (
  `id` int NOT NULL AUTO_INCREMENT,
  `year` int NOT NULL,
  `date` json DEFAULT NULL,
  `date_index` varchar(255) GENERATED ALWAYS AS (json_unquote(json_extract(`date`,_utf8mb3'$.path'))) STORED,
  PRIMARY KEY (`id`),
  KEY `year` (`year`),
  KEY `date_index` (`date_index`)
) ENGINE=InnoDB AUTO_INCREMENT=9 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_project`
--

DROP TABLE IF EXISTS `crm_project`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_project` (
  `id` int NOT NULL AUTO_INCREMENT,
  `createdAt` datetime NOT NULL COMMENT 'Создан',
  `userId` int NOT NULL COMMENT 'Создал',
  `contractualId` int DEFAULT NULL,
  `managerId` int DEFAULT NULL,
  `builderId` int DEFAULT NULL,
  `designerId` int DEFAULT NULL,
  `clientId` int NOT NULL COMMENT 'Клиент',
  `typeContract` int NOT NULL COMMENT 'Тип договора',
  `numberContract` varchar(250) NOT NULL COMMENT 'Номер договора',
  `object` text COMMENT 'Объект',
  `contactName` varchar(250) DEFAULT NULL COMMENT 'Контактное лицо на объекте',
  `contactPhone` varchar(50) DEFAULT NULL COMMENT 'Телефон контактного лица',
  `workMoskos` int DEFAULT '0' COMMENT 'Проработка МОСКОС',
  `noticeWorkMoskos` text COMMENT 'Комментарии к проработке МОСКОС',
  `workMgts` int DEFAULT '0' COMMENT 'Проработка в МГТС',
  `noticeWorkMgts` text COMMENT 'Комментарии к проработке в МГТС',
  `contractSigned` int DEFAULT '0' COMMENT 'Подписание договора',
  `noticeContractSigned` text COMMENT 'Комментарии к подписанию договора',
  `designMgts` int DEFAULT '0' COMMENT 'Эскиз в МГТС',
  `noticeDesignMgts` text COMMENT 'Комментарии к эскизам в МГТС',
  `survey` int DEFAULT '0' COMMENT 'Обследование объекта',
  `noticeSurvey` text COMMENT 'Комментарии к обследованию объекта',
  `letterTu` int DEFAULT '0' COMMENT 'Письма на ТУ',
  `noticeLetterTu` text COMMENT 'Комментарии к письмам на ТУ',
  `prepayment` int DEFAULT '0' COMMENT 'Аванс',
  `noticePrepayment` text COMMENT 'Комментарии к авансу',
  `letterToGupMoskol` int DEFAULT '0' COMMENT 'Письма в ГУП Москоллектор',
  `noticeLetterToGupMoskol` text COMMENT 'Комментарии к письмам в ГУП Москоллектор',
  `letterToGbnGormost` int DEFAULT '0' COMMENT 'Письма в ГБН Гормост',
  `noticeLetterToGbnGormost` text COMMENT 'Комментарии письмам в ГБН Гормост',
  `projectToGupMoskol` int DEFAULT '0' COMMENT 'Проект в ГУП Москоллектор',
  `noticeProjectToGupMoskol` text COMMENT 'Комментарии к проекту в ГУП Москоллектор',
  `projectToGbnGormost` int DEFAULT '0' COMMENT 'Проект в ГБН Гормост',
  `noticeProjectToGbnGormost` text COMMENT 'Комментарии к проекту в ГБН Гормост',
  `listToVisa` int DEFAULT '0' COMMENT 'Списки на допуск и выдача ордера',
  `noticeListToVisa` text COMMENT 'Комментарии к спискам на допуск и выдаче ордера',
  `emergencyOrder` int DEFAULT '0' COMMENT 'Aварийный ордер',
  `noticeEmergencyOrder` text COMMENT 'Комментарии аварийному ордеру',
  `oati` int DEFAULT '0' COMMENT 'Разрешение ОАТИ',
  `noticeOati` text COMMENT 'Комментарии разрешению ОАТИ',
  `installation` int DEFAULT '0' COMMENT 'Строительство объекта',
  `noticeInstallation` text COMMENT 'Комментарии к строительству объекта',
  `getTu` int DEFAULT '0' COMMENT 'Получение ТУ',
  `noticeGetTu` text COMMENT 'Комментарии к получению ТУ',
  `agreementRp` int DEFAULT '0' COMMENT 'Согласование РП',
  `noticeAgreementRp` text COMMENT 'Комментарии к согласованию РП',
  `letterToWork` int DEFAULT '0' COMMENT 'Письма на работы',
  `noticeLetterToWork` text COMMENT 'Комментарии к письмам на работы',
  `technicalPay` int DEFAULT '0' COMMENT 'Технадзор оплачен',
  `noticeTechnicalPay` text COMMENT 'Комментарии к оплате технадзора',
  `resolutionMgts` int DEFAULT '0' COMMENT 'Разрешения на производство работ в МГТС',
  `noticeResolutionMgts` text COMMENT 'Комментарии к разрешению МГТС',
  `giveResolutionMgts` int DEFAULT '0' COMMENT 'Разрешения МГТС сдано',
  `noticeGiveResolutionMgts` text COMMENT 'Комментарии к сдаче разрешения МГТС',
  `mgtsIdGet` int DEFAULT '0' COMMENT 'ИД в МГТС сдана',
  `noticeMgtsIdGet` text COMMENT 'Комментарии к ИД сдаче в МГТС',
  `idForClient` int DEFAULT '0' COMMENT 'ИД для заказчика',
  `noticeIdForClient` text COMMENT 'Комментарии к ИД для заказчика',
  `documentFinish` int DEFAULT '0' COMMENT 'Закрывающие документы',
  `noticeDocumentFinish` text COMMENT 'Комментарии к закрывающим документам',
  `payment` int DEFAULT '0' COMMENT 'Окончательный расчёт',
  `noticePayment` text COMMENT 'Комментарии к окончательному расчёту',
  `notice` text COMMENT 'Общие комментарии к проекту',
  `status` int DEFAULT '1' COMMENT 'Статус проекта',
  `realClient` varchar(255) DEFAULT NULL,
  `contactNameTech` varchar(255) NOT NULL DEFAULT '',
  `contactPhoneTech` varchar(255) NOT NULL DEFAULT '',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `createdAt` (`createdAt`),
  KEY `contractualId` (`contractualId`),
  KEY `managerId` (`managerId`),
  KEY `builderId` (`builderId`),
  KEY `designerId` (`designerId`),
  KEY `clientId` (`clientId`),
  KEY `typeContract` (`typeContract`),
  KEY `numberContract` (`numberContract`),
  KEY `object` (`object`(255)),
  KEY `contactName` (`contactName`),
  KEY `contactPhone` (`contactPhone`),
  KEY `workMoskos` (`workMoskos`),
  KEY `noticeWorkMoskos` (`noticeWorkMoskos`(255)),
  KEY `workMgts` (`workMgts`),
  KEY `noticeWorkMgts` (`noticeWorkMgts`(255)),
  KEY `contractSigned` (`contractSigned`),
  KEY `noticeContractSigned` (`noticeContractSigned`(255)),
  KEY `designMgts` (`designMgts`),
  KEY `noticeDesignMgts` (`noticeDesignMgts`(255)),
  KEY `survey` (`survey`),
  KEY `noticeSurvey` (`noticeSurvey`(255)),
  KEY `letterTu` (`letterTu`),
  KEY `noticeLetterTu` (`noticeLetterTu`(255)),
  KEY `prepayment` (`prepayment`),
  KEY `noticePrepayment` (`noticePrepayment`(255)),
  KEY `letterToGupMoskol` (`letterToGupMoskol`),
  KEY `noticeLetterToGupMoskol` (`noticeLetterToGupMoskol`(255)),
  KEY `letterToGbnGormost` (`letterToGbnGormost`),
  KEY `noticeLetterToGbnGormost` (`noticeLetterToGbnGormost`(255)),
  KEY `projectToGupMoskol` (`projectToGupMoskol`),
  KEY `noticeProjectToGupMoskol` (`noticeProjectToGupMoskol`(255)),
  KEY `projectToGbnGormost` (`projectToGbnGormost`),
  KEY `noticeProjectToGbnGormost` (`noticeProjectToGbnGormost`(255)),
  KEY `listToVisa` (`listToVisa`),
  KEY `noticeListToVisa` (`noticeListToVisa`(255)),
  KEY `emergencyOrder` (`emergencyOrder`),
  KEY `noticeEmergencyOrder` (`noticeEmergencyOrder`(255)),
  KEY `oati` (`oati`),
  KEY `noticeOati` (`noticeOati`(255)),
  KEY `installation` (`installation`),
  KEY `noticeInstallation` (`noticeInstallation`(255)),
  KEY `getTu` (`getTu`),
  KEY `noticeGetTu` (`noticeGetTu`(255)),
  KEY `agreementRp` (`agreementRp`),
  KEY `noticeAgreementRp` (`noticeAgreementRp`(255)),
  KEY `letterToWork` (`letterToWork`),
  KEY `noticeLetterToWork` (`noticeLetterToWork`(255)),
  KEY `technicalPay` (`technicalPay`),
  KEY `noticeTechnicalPay` (`noticeTechnicalPay`(255)),
  KEY `resolutionMgts` (`resolutionMgts`),
  KEY `noticeResolutionMgts` (`noticeResolutionMgts`(255)),
  KEY `giveResolutionMgts` (`giveResolutionMgts`),
  KEY `noticeGiveResolutionMgts` (`noticeGiveResolutionMgts`(255)),
  KEY `mgtsIdGet` (`mgtsIdGet`),
  KEY `noticeMgtsIdGet` (`noticeMgtsIdGet`(255)),
  KEY `idForClient` (`idForClient`),
  KEY `noticeIdForClient` (`noticeIdForClient`(255)),
  KEY `documentFinish` (`documentFinish`),
  KEY `noticeDocumentFinish` (`noticeDocumentFinish`(255)),
  KEY `payment` (`payment`),
  KEY `noticePayment` (`noticePayment`(255)),
  KEY `notice` (`notice`(255))
) ENGINE=InnoDB AUTO_INCREMENT=115 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectTasks`
--

DROP TABLE IF EXISTS `crm_projectTasks`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectTasks` (
  `id` int NOT NULL AUTO_INCREMENT,
  `projectId` int NOT NULL,
  `taskName` varchar(255) NOT NULL,
  `description` text,
  `status` varchar(50) DEFAULT 'pending',
  `assignedTo` int DEFAULT NULL,
  `createdAt` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updatedAt` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `deadline` date DEFAULT NULL,
  `priority` varchar(50) DEFAULT 'normal',
  PRIMARY KEY (`id`),
  KEY `projectId` (`projectId`),
  KEY `assignedTo` (`assignedTo`),
  CONSTRAINT `crm_projectTasks_ibfk_1` FOREIGN KEY (`projectId`) REFERENCES `crm_projects` (`id`),
  CONSTRAINT `crm_projectTasks_ibfk_2` FOREIGN KEY (`assignedTo`) REFERENCES `crm_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projects`
--

DROP TABLE IF EXISTS `crm_projects`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projects` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID проекта',
  `projectId` int unsigned DEFAULT NULL COMMENT 'Номер проекта',
  `onceId` int unsigned DEFAULT NULL COMMENT 'Аварийная заявка',
  `templateId` int NOT NULL DEFAULT '0' COMMENT 'Шаблон',
  `contractualId` int DEFAULT NULL COMMENT 'Управляющий (id 2)',
  `managerId` int DEFAULT NULL COMMENT 'Менеджер проектов',
  `builderId` int DEFAULT NULL COMMENT 'Производитель работ',
  `pilotmanagerId` int DEFAULT NULL COMMENT 'Начальник участка',
  `pilotdesignerId` int DEFAULT NULL COMMENT 'Руководитель ОП',
  `designerId` int DEFAULT NULL COMMENT 'Проектировщик',
  `comments` text NOT NULL COMMENT 'Общие комментарии к проекту',
  `created` date NOT NULL COMMENT 'Создан',
  `completed` datetime DEFAULT NULL,
  `mediumActive` int DEFAULT NULL,
  `contractType` int NOT NULL COMMENT 'Тип договора',
  `contractNumber` varchar(255) NOT NULL COMMENT 'Номер договора',
  `contractSigned` int NOT NULL DEFAULT '0',
  `contractSignedDate` date DEFAULT NULL,
  `buildingTerm` int NOT NULL DEFAULT '0',
  `userId` int NOT NULL COMMENT 'Создал',
  `clientId` int NOT NULL COMMENT 'Клиент',
  `realClient` varchar(255) DEFAULT NULL COMMENT 'Клиент (для прораба)',
  `objectContact` varchar(255) NOT NULL COMMENT 'Контактное лицо',
  `objectContactPhone` varchar(255) NOT NULL COMMENT 'Телефон конт. лица',
  `clientContactId` int DEFAULT NULL COMMENT 'id Контактное лицо (тех)',
  `objectContactPhoneTech` varchar(255) DEFAULT '' COMMENT 'Телефон (тех)',
  `buildingType` int NOT NULL COMMENT 'Тип строительства',
  `cableType` int DEFAULT NULL COMMENT 'Тип кабеля',
  `ready` float NOT NULL DEFAULT '0' COMMENT 'Готовность',
  `readyExplore` float NOT NULL DEFAULT '0',
  `readyActive` float NOT NULL DEFAULT '0',
  `readyComplete` float NOT NULL DEFAULT '0',
  `readyDocuments` float NOT NULL DEFAULT '0',
  `readyExploreCount` int NOT NULL DEFAULT '0',
  `readyActiveCount` int NOT NULL DEFAULT '0',
  `readyCompleteCount` int NOT NULL DEFAULT '0',
  `readyDocumentsCount` float NOT NULL DEFAULT '0',
  `advance` int NOT NULL DEFAULT '1' COMMENT 'Аванс',
  `inputPayments` int NOT NULL DEFAULT '0' COMMENT 'Входящие платежи',
  `status` int NOT NULL DEFAULT '1' COMMENT 'Статус',
  `accessKey` varchar(14) NOT NULL,
  `oncePaymentMethod` tinyint(1) NOT NULL DEFAULT '1',
  `realizationDates` text NOT NULL,
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `projectId` (`projectId`),
  KEY `clientId` (`clientId`),
  KEY `templateId` (`templateId`),
  KEY `onceId` (`onceId`),
  KEY `contractualId` (`contractualId`),
  KEY `managerId` (`managerId`),
  KEY `builderId` (`builderId`),
  KEY `pilotmanagerId` (`pilotmanagerId`),
  KEY `pilotdesignerId` (`pilotdesignerId`),
  KEY `designerId` (`designerId`),
  KEY `comments` (`comments`(255)),
  KEY `created` (`created`),
  KEY `completed` (`completed`),
  KEY `mediumActive` (`mediumActive`),
  KEY `contractType` (`contractType`),
  KEY `contractNumber` (`contractNumber`),
  KEY `contractSigned` (`contractSigned`),
  KEY `contractSignedDate` (`contractSignedDate`),
  KEY `buildingTerm` (`buildingTerm`),
  KEY `realClient` (`realClient`),
  KEY `objectContact` (`objectContact`),
  KEY `objectContactPhone` (`objectContactPhone`),
  KEY `objectContactTech` (`clientContactId`),
  KEY `objectContactPhoneTech` (`objectContactPhoneTech`),
  KEY `buildingType` (`buildingType`),
  KEY `cableType` (`cableType`),
  KEY `ready` (`ready`),
  KEY `readyExplore` (`readyExplore`),
  KEY `readyActive` (`readyActive`),
  KEY `readyComplete` (`readyComplete`),
  KEY `readyDocuments` (`readyDocuments`),
  KEY `readyExploreCount` (`readyExploreCount`),
  KEY `readyActiveCount` (`readyActiveCount`),
  KEY `readyCompleteCount` (`readyCompleteCount`),
  KEY `readyDocumentsCount` (`readyDocumentsCount`),
  KEY `advance` (`advance`),
  KEY `inputPayments` (`inputPayments`),
  KEY `status` (`status`),
  KEY `accessKey` (`accessKey`),
  KEY `oncePaymentMethod` (`oncePaymentMethod`),
  KEY `realizationDates` (`realizationDates`(255)),
  CONSTRAINT `crm_projects_ibfk_1` FOREIGN KEY (`userId`) REFERENCES `crm_user` (`id`),
  CONSTRAINT `crm_projects_ibfk_2` FOREIGN KEY (`clientId`) REFERENCES `crm_client` (`id`),
  CONSTRAINT `crm_projects_ibfk_3` FOREIGN KEY (`templateId`) REFERENCES `crm_projectsTemplates` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2275 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsAdvanceAccess`
--

DROP TABLE IF EXISTS `crm_projectsAdvanceAccess`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsAdvanceAccess` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `projectId` int DEFAULT NULL COMMENT 'Проект',
  `roleId` int DEFAULT NULL COMMENT 'Роль',
  `userId` int DEFAULT NULL COMMENT 'Сотрудник',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `projectId` (`projectId`),
  KEY `roleId` (`roleId`)
) ENGINE=InnoDB AUTO_INCREMENT=42 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsBuildingTypeCANAL`
--

DROP TABLE IF EXISTS `crm_projectsBuildingTypeCANAL`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsBuildingTypeCANAL` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `projectId` int DEFAULT NULL COMMENT 'Проект',
  `city` varchar(255) NOT NULL COMMENT 'Город',
  `street` varchar(255) NOT NULL COMMENT 'Улица',
  `streetType` int NOT NULL DEFAULT '0' COMMENT 'Тип улицы',
  `house` varchar(255) NOT NULL COMMENT 'Дом',
  `housing` varchar(255) DEFAULT NULL COMMENT 'Корпус',
  `building` varchar(255) DEFAULT NULL COMMENT 'Строение',
  `buildingType` int DEFAULT '0' COMMENT 'Тип сооружения',
  `buildingNumber` varchar(255) DEFAULT NULL COMMENT 'Номер сооружения',
  `status` int NOT NULL DEFAULT '1' COMMENT 'Статус',
  PRIMARY KEY (`id`),
  KEY `projectId` (`projectId`),
  KEY `city` (`city`),
  KEY `street` (`street`),
  KEY `streetType` (`streetType`),
  KEY `house` (`house`),
  KEY `housing` (`housing`),
  KEY `building` (`building`),
  KEY `buildingType` (`buildingType`),
  KEY `buildingNumber` (`buildingNumber`),
  KEY `status` (`status`),
  CONSTRAINT `crm_projectsBuildingTypeCANAL_ibfk_1` FOREIGN KEY (`projectId`) REFERENCES `crm_projects` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=228 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsBuildingTypeSKS`
--

DROP TABLE IF EXISTS `crm_projectsBuildingTypeSKS`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsBuildingTypeSKS` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `projectId` int DEFAULT NULL COMMENT 'Проект',
  `city` varchar(255) NOT NULL COMMENT 'Город',
  `street` varchar(255) NOT NULL COMMENT 'Улица',
  `streetType` int NOT NULL DEFAULT '0' COMMENT 'Тип улицы',
  `house` varchar(255) DEFAULT NULL COMMENT 'Дом',
  `housing` varchar(255) DEFAULT NULL COMMENT 'Корпус',
  `building` varchar(255) DEFAULT NULL COMMENT 'Строение',
  `status` int NOT NULL DEFAULT '1' COMMENT 'Статус',
  PRIMARY KEY (`id`),
  KEY `projectId` (`projectId`),
  KEY `city` (`city`),
  KEY `street` (`street`),
  KEY `streetType` (`streetType`),
  KEY `house` (`house`),
  KEY `housing` (`housing`),
  KEY `building` (`building`),
  KEY `status` (`status`),
  CONSTRAINT `crm_projectsBuildingTypeSKS_ibfk_1` FOREIGN KEY (`projectId`) REFERENCES `crm_projects` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=113 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsBuildingTypeVOK`
--

DROP TABLE IF EXISTS `crm_projectsBuildingTypeVOK`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsBuildingTypeVOK` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `projectId` int DEFAULT NULL COMMENT 'Проект',
  `city` varchar(255) NOT NULL COMMENT 'Город',
  `street` varchar(255) NOT NULL COMMENT 'Улица',
  `streetType` int NOT NULL DEFAULT '0' COMMENT 'Тип улицы',
  `house` varchar(255) NOT NULL COMMENT 'Дом',
  `housing` varchar(255) DEFAULT NULL COMMENT 'Корпус',
  `building` varchar(255) DEFAULT NULL COMMENT 'Строение',
  `buildingType` int DEFAULT '0' COMMENT 'Тип сооружения',
  `buildingNumber` varchar(255) DEFAULT NULL COMMENT 'Номер сооружения',
  `cableType` int DEFAULT NULL COMMENT 'Тип кабеля',
  `status` int NOT NULL DEFAULT '1' COMMENT 'Статус',
  PRIMARY KEY (`id`),
  KEY `projectId` (`projectId`),
  KEY `city` (`city`),
  KEY `street` (`street`),
  KEY `streetType` (`streetType`),
  KEY `house` (`house`),
  KEY `housing` (`housing`),
  KEY `building` (`building`),
  KEY `buildingType` (`buildingType`),
  KEY `buildingNumber` (`buildingNumber`),
  KEY `cableType` (`cableType`),
  KEY `status` (`status`),
  CONSTRAINT `crm_projectsBuildingTypeVOK_ibfk_1` FOREIGN KEY (`projectId`) REFERENCES `crm_projects` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=3726 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsCost`
--

DROP TABLE IF EXISTS `crm_projectsCost`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsCost` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `projectId` int NOT NULL COMMENT 'Проект',
  `sum` decimal(15,2) NOT NULL COMMENT 'Сумма',
  `comment` text COMMENT 'Комментарий',
  `status` int NOT NULL DEFAULT '1' COMMENT 'Статус',
  PRIMARY KEY (`id`),
  KEY `projectId` (`projectId`),
  KEY `sum` (`sum`),
  KEY `comment` (`comment`(255)),
  KEY `status` (`status`),
  CONSTRAINT `crm_projectsCost_ibfk_1` FOREIGN KEY (`projectId`) REFERENCES `crm_projects` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=2614 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsCostAccess`
--

DROP TABLE IF EXISTS `crm_projectsCostAccess`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsCostAccess` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `projectId` int NOT NULL COMMENT 'Проект',
  `roleId` int DEFAULT NULL COMMENT 'Роль',
  `userId` int DEFAULT NULL COMMENT 'Сотрудник',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `projectId` (`projectId`),
  KEY `roleId` (`roleId`),
  CONSTRAINT `crm_projectsCostAccess_ibfk_1` FOREIGN KEY (`projectId`) REFERENCES `crm_projects` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=10556 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsDelegate`
--

DROP TABLE IF EXISTS `crm_projectsDelegate`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsDelegate` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `userId` int NOT NULL COMMENT 'Сотрудник',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`)
) ENGINE=InnoDB AUTO_INCREMENT=45 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsDocData`
--

DROP TABLE IF EXISTS `crm_projectsDocData`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsDocData` (
  `id` int NOT NULL AUTO_INCREMENT,
  `projectId` int NOT NULL,
  `tuNum` varchar(20) NOT NULL COMMENT 'Номер ТУ',
  `tuDate` date NOT NULL COMMENT 'Дата получения ТУ',
  `bildPirNum` varchar(20) NOT NULL COMMENT 'Номер счета ПИР',
  `bildPirDate` date DEFAULT NULL COMMENT 'Дата оплаты ПИР',
  `bildAccesNum` varchar(20) NOT NULL COMMENT 'Счет за доступ в ЛКС',
  `bildAccesDate` date DEFAULT NULL COMMENT 'Дата счета за доступ',
  `soglProjNum` varchar(20) NOT NULL COMMENT 'Номер согласования РП',
  `soglProjDate` date DEFAULT NULL COMMENT 'Дата согласования',
  `cableMark` varchar(40) NOT NULL COMMENT 'Марка кабеля',
  `cableNum` varchar(120) NOT NULL COMMENT 'Номер кабеля',
  `cableMetrs` decimal(12,2) NOT NULL COMMENT 'Метров кабеля в РП',
  `muftNum` int NOT NULL COMMENT 'Кол-во муфт',
  `listOfWorks` text NOT NULL,
  PRIMARY KEY (`id`),
  KEY `projectId` (`projectId`),
  KEY `tuNum` (`tuNum`),
  KEY `tuDate` (`tuDate`),
  KEY `bildPirNum` (`bildPirNum`),
  KEY `bildPirDate` (`bildPirDate`),
  KEY `bildAccesNum` (`bildAccesNum`),
  KEY `bildAccesDate` (`bildAccesDate`),
  KEY `soglProjNum` (`soglProjNum`),
  KEY `soglProjDate` (`soglProjDate`),
  KEY `cableMark` (`cableMark`),
  KEY `cableNum` (`cableNum`),
  KEY `cableMetrs` (`cableMetrs`),
  KEY `muftNum` (`muftNum`),
  KEY `listOfWorks` (`listOfWorks`(255)),
  CONSTRAINT `crm_projectsDocData_ibfk_1` FOREIGN KEY (`projectId`) REFERENCES `crm_projects` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=3461 DEFAULT CHARSET=utf8mb3 COMMENT='Данные е для проекта';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsDocNumData`
--

DROP TABLE IF EXISTS `crm_projectsDocNumData`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsDocNumData` (
  `id` int NOT NULL AUTO_INCREMENT,
  `optionId` int NOT NULL,
  `num` varchar(20) NOT NULL COMMENT 'Номер документа',
  `date` date NOT NULL,
  PRIMARY KEY (`id`),
  KEY `optionId` (`optionId`),
  KEY `num` (`num`),
  KEY `date` (`date`)
) ENGINE=InnoDB AUTO_INCREMENT=809 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsOptionCalendarData`
--

DROP TABLE IF EXISTS `crm_projectsOptionCalendarData`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsOptionCalendarData` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `optionId` int NOT NULL COMMENT 'Задача',
  `date` date NOT NULL COMMENT 'Дата',
  PRIMARY KEY (`id`),
  KEY `optionId` (`optionId`),
  KEY `date` (`date`),
  CONSTRAINT `crm_projectsOptionCalendarData_ibfk_1` FOREIGN KEY (`optionId`) REFERENCES `crm_projectsOptions` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=14264 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsOptionFilesData`
--

DROP TABLE IF EXISTS `crm_projectsOptionFilesData`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsOptionFilesData` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `optionId` int NOT NULL COMMENT 'Функция',
  `documentId` int NOT NULL COMMENT 'Документ',
  PRIMARY KEY (`id`),
  KEY `optionId` (`optionId`),
  KEY `documentId` (`documentId`),
  CONSTRAINT `crm_projectsOptionFilesData_ibfk_1` FOREIGN KEY (`optionId`) REFERENCES `crm_projectsOptions` (`id`) ON DELETE CASCADE,
  CONSTRAINT `crm_projectsOptionFilesData_ibfk_2` FOREIGN KEY (`documentId`) REFERENCES `crm_documents` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=3161 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsOptionInputPaymentsData`
--

DROP TABLE IF EXISTS `crm_projectsOptionInputPaymentsData`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsOptionInputPaymentsData` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `optionId` int NOT NULL COMMENT 'Задача',
  `sum` decimal(15,2) NOT NULL COMMENT 'Сумма',
  `userId` int NOT NULL COMMENT 'Сотрудник',
  `comment` text COMMENT 'Комментарий',
  `date` datetime NOT NULL COMMENT 'Дата',
  `datepay` datetime DEFAULT NULL COMMENT 'Дата оплаты',
  `status` int NOT NULL DEFAULT '1' COMMENT 'Статус',
  `paid` int NOT NULL COMMENT 'Состояние оплаты множественных платежей',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `optionId` (`optionId`),
  KEY `sum` (`sum`),
  KEY `comment` (`comment`(255)),
  KEY `date` (`date`),
  KEY `datepay` (`datepay`),
  KEY `status` (`status`),
  KEY `paid` (`paid`),
  KEY `idx_paid_status_optionId` (`paid`,`status`,`optionId`),
  KEY `idx_optionId_date` (`optionId`,`datepay`),
  KEY `idx_date` (`date`),
  KEY `idx_project_status` (`optionId`,`paid`),
  CONSTRAINT `crm_projectsOptionInputPaymentsData_ibfk_1` FOREIGN KEY (`optionId`) REFERENCES `crm_projectsOptions` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `crm_projectsOptionInputPaymentsData_ibfk_2` FOREIGN KEY (`userId`) REFERENCES `crm_user` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=3365 DEFAULT CHARSET=utf8mb3 COMMENT='Данные по оплатам в задачах проекта';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsOptionMetersData`
--

DROP TABLE IF EXISTS `crm_projectsOptionMetersData`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsOptionMetersData` (
  `id` int NOT NULL AUTO_INCREMENT,
  `optionId` int NOT NULL,
  `value` float NOT NULL,
  PRIMARY KEY (`id`),
  KEY `optionId` (`optionId`),
  KEY `value` (`value`),
  CONSTRAINT `crm_projectsOptionMetersData_ibfk_1` FOREIGN KEY (`optionId`) REFERENCES `crm_projectsOptions` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=3259 DEFAULT CHARSET=utf8mb3 COMMENT='Метраж в задачах';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsOptionPerformersData`
--

DROP TABLE IF EXISTS `crm_projectsOptionPerformersData`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsOptionPerformersData` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `optionId` int NOT NULL COMMENT 'Задача',
  `userId` int NOT NULL COMMENT 'Сотрудник',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `optionId` (`optionId`),
  CONSTRAINT `crm_projectsOptionPerformersData_ibfk_1` FOREIGN KEY (`optionId`) REFERENCES `crm_projectsOptions` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=7867 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsOptionStatusData`
--

DROP TABLE IF EXISTS `crm_projectsOptionStatusData`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsOptionStatusData` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `optionId` int NOT NULL COMMENT 'Задача',
  `statusId` int DEFAULT NULL COMMENT 'Статус',
  `type` int NOT NULL DEFAULT '1' COMMENT 'Тип статуса 1- в работе, 2-да, 3- не обяз',
  `date` date DEFAULT NULL COMMENT 'Дата изменения статуса',
  PRIMARY KEY (`id`),
  KEY `optionId` (`optionId`),
  KEY `statusId` (`statusId`),
  KEY `type` (`type`),
  KEY `date` (`date`),
  CONSTRAINT `crm_projectsOptionStatusData_ibfk_2` FOREIGN KEY (`optionId`) REFERENCES `crm_projectsOptions` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=82760 DEFAULT CHARSET=utf8mb3 COMMENT='Статусы задач проектов';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsOptionStatuses`
--

DROP TABLE IF EXISTS `crm_projectsOptionStatuses`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsOptionStatuses` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `status` varchar(30) NOT NULL COMMENT 'Статус',
  `type` int NOT NULL DEFAULT '1' COMMENT 'Тип статуса',
  PRIMARY KEY (`id`),
  KEY `status` (`status`),
  KEY `type` (`type`)
) ENGINE=InnoDB AUTO_INCREMENT=141 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsOptions`
--

DROP TABLE IF EXISTS `crm_projectsOptions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsOptions` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `rowNumber` float NOT NULL COMMENT 'Номер строки',
  `projectId` int NOT NULL COMMENT 'ID Проекта',
  `optionId` int NOT NULL COMMENT 'Задача',
  `function` int NOT NULL COMMENT 'Функция',
  `comment` text COMMENT 'Комментарий',
  PRIMARY KEY (`id`),
  KEY `projectId` (`projectId`),
  KEY `optionId` (`optionId`),
  KEY `rowNumber` (`rowNumber`),
  KEY `function` (`function`),
  KEY `comment` (`comment`(255)),
  CONSTRAINT `crm_projectsOptions_ibfk_1` FOREIGN KEY (`optionId`) REFERENCES `crm_projectsOptionsList` (`id`),
  CONSTRAINT `crm_projectsOptions_ibfk_2` FOREIGN KEY (`projectId`) REFERENCES `crm_projects` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=200712 DEFAULT CHARSET=utf8mb3 COMMENT='Список задач в проектах';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsOptionsAccess`
--

DROP TABLE IF EXISTS `crm_projectsOptionsAccess`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsOptionsAccess` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `optionId` int NOT NULL COMMENT 'Задача по проекту',
  `roleId` int DEFAULT NULL COMMENT 'Роль',
  `userId` int DEFAULT NULL COMMENT 'Сотрудник',
  `accessType` int NOT NULL DEFAULT '0' COMMENT 'Доступно',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `roleId` (`roleId`),
  KEY `optionId` (`optionId`),
  KEY `accessType` (`accessType`),
  CONSTRAINT `crm_projectsOptionsAccess_ibfk_1` FOREIGN KEY (`optionId`) REFERENCES `crm_projectsOptions` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `crm_projectsOptionsAccess_ibfk_2` FOREIGN KEY (`roleId`) REFERENCES `crm_roles` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=8104799 DEFAULT CHARSET=utf8mb3 COMMENT='Доступ к задачам в проекте';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsOptionsAnalytics`
--

DROP TABLE IF EXISTS `crm_projectsOptionsAnalytics`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsOptionsAnalytics` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'Номер строки',
  `optionId` int NOT NULL COMMENT 'Номер задачи',
  `taskId` int NOT NULL COMMENT 'id задачи',
  `statusId` int DEFAULT NULL COMMENT 'Статус задачи',
  `type` int NOT NULL COMMENT 'Тип статуса 1-в работе, 2-завершена, 3-не требуется',
  `userId` int NOT NULL COMMENT 'Имя пользователя',
  `dateTime` datetime NOT NULL COMMENT 'Дата и время',
  PRIMARY KEY (`id`),
  KEY `taskId` (`taskId`),
  KEY `optionId` (`optionId`),
  KEY `crm_projectsOptionsAnalytics_ibfk_3` (`statusId`),
  KEY `userId` (`userId`),
  KEY `type` (`type`),
  KEY `dateTime` (`dateTime`),
  CONSTRAINT `crm_projectsOptionsAnalytics_ibfk_1` FOREIGN KEY (`taskId`) REFERENCES `crm_projectsOptionsList` (`id`),
  CONSTRAINT `crm_projectsOptionsAnalytics_ibfk_2` FOREIGN KEY (`optionId`) REFERENCES `crm_projectsOptions` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `crm_projectsOptionsAnalytics_ibfk_4` FOREIGN KEY (`userId`) REFERENCES `crm_user` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=61146 DEFAULT CHARSET=utf8mb3 COMMENT='Аналитика по задачам';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsOptionsGroupName`
--

DROP TABLE IF EXISTS `crm_projectsOptionsGroupName`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsOptionsGroupName` (
  `id` int NOT NULL AUTO_INCREMENT,
  `groupName` varchar(48) NOT NULL,
  `description` varchar(255) NOT NULL DEFAULT '',
  `managerId` int DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `fk_group_manager` (`managerId`),
  CONSTRAINT `fk_group_manager` FOREIGN KEY (`managerId`) REFERENCES `crm_user` (`id`) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=24 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsOptionsList`
--

DROP TABLE IF EXISTS `crm_projectsOptionsList`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsOptionsList` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `title` varchar(255) NOT NULL COMMENT 'Задача',
  `group` int NOT NULL COMMENT 'Группа задач',
  `visible` int NOT NULL COMMENT 'Видимый заказчику',
  `type` int NOT NULL DEFAULT '0',
  `parentTask` int DEFAULT NULL COMMENT 'Родительская задача',
  `days` int NOT NULL DEFAULT '0',
  `unsignedTerm` int NOT NULL DEFAULT '0' COMMENT 'Без договора',
  `checkIfDoneId` text NOT NULL,
  `functionData` json NOT NULL,
  `description` text,
  `toNotification` tinyint(1) DEFAULT NULL,
  `averageLeadTime` int DEFAULT NULL COMMENT 'Среднее время',
  `upperLevel` int NOT NULL COMMENT 'отклонения % ',
  `lowerLevel` int NOT NULL COMMENT 'отклонения %',
  `moscoin` decimal(4,2) NOT NULL,
  `executeOnStart` json DEFAULT NULL,
  `executeOnComplete` json DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `crm_projectsOptionsList_ibfk_1` (`group`),
  KEY `title` (`title`),
  KEY `visible` (`visible`),
  KEY `type` (`type`),
  KEY `parentTask` (`parentTask`),
  KEY `days` (`days`),
  KEY `unsignedTerm` (`unsignedTerm`),
  KEY `checkIfDoneId` (`checkIfDoneId`(255)),
  KEY `description` (`description`(255)),
  KEY `toNotification` (`toNotification`),
  KEY `averageLeadTime` (`averageLeadTime`),
  KEY `upperLevel` (`upperLevel`),
  KEY `lowerLevel` (`lowerLevel`),
  KEY `moscoin` (`moscoin`)
) ENGINE=InnoDB AUTO_INCREMENT=365 DEFAULT CHARSET=utf8mb3 COMMENT='Список задач и регламент';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsOptionsListAccess`
--

DROP TABLE IF EXISTS `crm_projectsOptionsListAccess`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsOptionsListAccess` (
  `id` int NOT NULL AUTO_INCREMENT,
  `taskId` int NOT NULL,
  `roleId` int DEFAULT NULL,
  `userId` int DEFAULT NULL,
  `accessType` int NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2515 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsOptionsListPlane`
--

DROP TABLE IF EXISTS `crm_projectsOptionsListPlane`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsOptionsListPlane` (
  `id` int NOT NULL AUTO_INCREMENT,
  `title` varchar(255) NOT NULL,
  `description` text,
  `nextTaskId` int DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=9 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsOptionsListStatuses`
--

DROP TABLE IF EXISTS `crm_projectsOptionsListStatuses`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsOptionsListStatuses` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `optionId` int NOT NULL COMMENT 'Задача',
  `statusId` int NOT NULL COMMENT 'Статус',
  PRIMARY KEY (`id`),
  KEY `optionId` (`optionId`),
  KEY `statusId` (`statusId`),
  CONSTRAINT `crm_projectsOptionsListStatuses_ibfk_2` FOREIGN KEY (`optionId`) REFERENCES `crm_projectsOptionsList` (`id`),
  CONSTRAINT `crm_projectsOptionsListStatuses_ibfk_3` FOREIGN KEY (`statusId`) REFERENCES `crm_projectsOptionStatuses` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB AUTO_INCREMENT=14343 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsPrimeCost`
--

DROP TABLE IF EXISTS `crm_projectsPrimeCost`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsPrimeCost` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `projectId` int unsigned NOT NULL,
  `sum` decimal(12,2) unsigned NOT NULL,
  `comment` varchar(255) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `projectId` (`projectId`),
  KEY `sum` (`sum`),
  KEY `comment` (`comment`)
) ENGINE=InnoDB AUTO_INCREMENT=30 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsSmeta`
--

DROP TABLE IF EXISTS `crm_projectsSmeta`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsSmeta` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `projectId` int NOT NULL COMMENT 'Проект',
  `smetaJSON` longtext CHARACTER SET utf8mb3 COLLATE utf8mb3_general_ci NOT NULL,
  `cablelength` int NOT NULL,
  `methods` text NOT NULL,
  `tableStart` text NOT NULL,
  `smetaHead1` text NOT NULL,
  `smetaHead2` text NOT NULL,
  `smeta` longtext CHARACTER SET utf8mb3 COLLATE utf8mb3_general_ci NOT NULL COMMENT 'Смета',
  `smetaFull` longtext CHARACTER SET utf8mb3 COLLATE utf8mb3_general_ci NOT NULL,
  `fileName` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `projectId` (`projectId`),
  KEY `cablelength` (`cablelength`),
  KEY `methods` (`methods`(255)),
  KEY `tableStart` (`tableStart`(255)),
  KEY `smetaHead1` (`smetaHead1`(255)),
  KEY `smetaHead2` (`smetaHead2`(255)),
  KEY `smeta` (`smeta`(255)),
  KEY `smetaFull` (`smetaFull`(255)),
  KEY `fileName` (`fileName`)
) ENGINE=InnoDB AUTO_INCREMENT=2063 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsSmeta2`
--

DROP TABLE IF EXISTS `crm_projectsSmeta2`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsSmeta2` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `projectId` int NOT NULL COMMENT 'Проект',
  `smetaJSON` text NOT NULL,
  `cablelength` int NOT NULL,
  `methods` text NOT NULL,
  `tableStart` text NOT NULL,
  `smetaHead1` text NOT NULL,
  `smetaHead2` text NOT NULL,
  `smeta` text NOT NULL COMMENT 'Смета',
  `smetaFull` text NOT NULL,
  `fileName` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `projectId` (`projectId`),
  KEY `smetaJSON` (`smetaJSON`(255)),
  KEY `cablelength` (`cablelength`),
  KEY `methods` (`methods`(255)),
  KEY `tableStart` (`tableStart`(255)),
  KEY `smetaHead1` (`smetaHead1`(255)),
  KEY `smetaHead2` (`smetaHead2`(255)),
  KEY `smeta` (`smeta`(255)),
  KEY `smetaFull` (`smetaFull`(255)),
  KEY `fileName` (`fileName`)
) ENGINE=InnoDB AUTO_INCREMENT=56 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsSmetaMaterialSaves`
--

DROP TABLE IF EXISTS `crm_projectsSmetaMaterialSaves`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsSmetaMaterialSaves` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `projectId` int unsigned NOT NULL,
  `materialId` int unsigned NOT NULL,
  `cost` decimal(12,2) NOT NULL,
  `costUsd` decimal(12,2) NOT NULL DEFAULT '0.00',
  PRIMARY KEY (`id`),
  KEY `projectId` (`projectId`),
  KEY `materialId` (`materialId`),
  KEY `cost` (`cost`),
  KEY `costUsd` (`costUsd`)
) ENGINE=InnoDB AUTO_INCREMENT=3529 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsSmetaServiceSaves`
--

DROP TABLE IF EXISTS `crm_projectsSmetaServiceSaves`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsSmetaServiceSaves` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `projectId` int unsigned NOT NULL,
  `serviceId` int unsigned NOT NULL,
  `cost` decimal(12,2) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `projectId` (`projectId`),
  KEY `serviceId` (`serviceId`),
  KEY `cost` (`cost`)
) ENGINE=InnoDB AUTO_INCREMENT=8452 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsStreetTypes`
--

DROP TABLE IF EXISTS `crm_projectsStreetTypes`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsStreetTypes` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `type` varchar(255) NOT NULL COMMENT 'Тип улицы',
  PRIMARY KEY (`id`),
  KEY `type` (`type`)
) ENGINE=InnoDB AUTO_INCREMENT=16 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsTasksTemplateTasks`
--

DROP TABLE IF EXISTS `crm_projectsTasksTemplateTasks`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsTasksTemplateTasks` (
  `id` int NOT NULL AUTO_INCREMENT,
  `templateId` int NOT NULL,
  `taskId` json NOT NULL,
  `createdAt` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `templateId` (`templateId`),
  CONSTRAINT `crm_projectsTasksTemplateTasks_ibfk_1` FOREIGN KEY (`templateId`) REFERENCES `crm_projectsTasksTemplates` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=16 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsTasksTemplates`
--

DROP TABLE IF EXISTS `crm_projectsTasksTemplates`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsTasksTemplates` (
  `id` int NOT NULL AUTO_INCREMENT,
  `userId` int NOT NULL,
  `templateName` varchar(255) NOT NULL,
  `createdAt` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updatedAt` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  CONSTRAINT `crm_projectsTasksTemplates_ibfk_1` FOREIGN KEY (`userId`) REFERENCES `crm_user` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=15 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsTemplates`
--

DROP TABLE IF EXISTS `crm_projectsTemplates`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsTemplates` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `name` varchar(255) NOT NULL COMMENT 'Название',
  `status` int NOT NULL DEFAULT '1',
  PRIMARY KEY (`id`),
  KEY `name` (`name`),
  KEY `status` (`status`)
) ENGINE=InnoDB AUTO_INCREMENT=39 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsTemplatesOptions`
--

DROP TABLE IF EXISTS `crm_projectsTemplatesOptions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsTemplatesOptions` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'projectsTemplatesOptionsAccess ID',
  `rowNumber` float NOT NULL COMMENT 'Номер строки',
  `templateId` int NOT NULL COMMENT 'ID Проекта',
  `optionId` int NOT NULL COMMENT 'Задача',
  `function` int NOT NULL COMMENT 'Функция',
  `comment` text COMMENT 'Комментарий',
  PRIMARY KEY (`id`),
  KEY `optionId` (`optionId`),
  KEY `templateId` (`templateId`),
  KEY `rowNumber` (`rowNumber`),
  KEY `function` (`function`),
  KEY `comment` (`comment`(255)),
  CONSTRAINT `crm_projectsTemplatesOptions_ibfk_1` FOREIGN KEY (`optionId`) REFERENCES `crm_projectsOptionsList` (`id`),
  CONSTRAINT `crm_projectsTemplatesOptions_ibfk_2` FOREIGN KEY (`templateId`) REFERENCES `crm_projectsTemplates` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=4392 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_projectsTemplatesOptionsAccess`
--

DROP TABLE IF EXISTS `crm_projectsTemplatesOptionsAccess`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_projectsTemplatesOptionsAccess` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `optionId` int NOT NULL COMMENT 'projectsTemplatesOptions ID',
  `roleId` int DEFAULT NULL COMMENT 'Роль',
  `userId` int DEFAULT NULL COMMENT 'Сотрудник',
  `accessType` int NOT NULL DEFAULT '0' COMMENT 'Доступно',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `roleId` (`roleId`),
  KEY `optionId` (`optionId`),
  KEY `accessType` (`accessType`),
  CONSTRAINT `crm_projectsTemplatesOptionsAccess_ibfk_1` FOREIGN KEY (`roleId`) REFERENCES `crm_roles` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB AUTO_INCREMENT=27402 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_qualities`
--

DROP TABLE IF EXISTS `crm_qualities`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_qualities` (
  `id` int NOT NULL AUTO_INCREMENT,
  `title` text NOT NULL,
  `questionsId` json NOT NULL,
  PRIMARY KEY (`id`),
  KEY `title` (`title`(255))
) ENGINE=InnoDB AUTO_INCREMENT=27 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_questions`
--

DROP TABLE IF EXISTS `crm_questions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_questions` (
  `id` int NOT NULL AUTO_INCREMENT,
  `text` text NOT NULL,
  `qualitiesId` json NOT NULL,
  PRIMARY KEY (`id`),
  KEY `text` (`text`(255))
) ENGINE=InnoDB AUTO_INCREMENT=50 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_ratingStatuses`
--

DROP TABLE IF EXISTS `crm_ratingStatuses`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_ratingStatuses` (
  `id` int NOT NULL AUTO_INCREMENT,
  `status` varchar(30) NOT NULL,
  `rating` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `status` (`status`),
  KEY `rating` (`rating`)
) ENGINE=InnoDB AUTO_INCREMENT=11 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_roles`
--

DROP TABLE IF EXISTS `crm_roles`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_roles` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(255) DEFAULT NULL COMMENT 'Название роли',
  `groupId` varchar(20) NOT NULL,
  `status` int DEFAULT NULL COMMENT 'Статус',
  `created` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Время создания',
  `updated` timestamp NULL DEFAULT NULL COMMENT 'Время обновления',
  PRIMARY KEY (`id`),
  KEY `name` (`name`),
  KEY `groupId` (`groupId`),
  KEY `status` (`status`),
  KEY `created` (`created`),
  KEY `updated` (`updated`)
) ENGINE=InnoDB AUTO_INCREMENT=26 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_routEvents`
--

DROP TABLE IF EXISTS `crm_routEvents`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_routEvents` (
  `id` int NOT NULL AUTO_INCREMENT,
  `documentId` int DEFAULT NULL COMMENT 'Идентификатор документа',
  `senderUserId` int DEFAULT NULL COMMENT 'Идентификатор пользователя-отправителя',
  `recipientUserId` int DEFAULT NULL COMMENT 'Идентификатор пользователя-получателя',
  `notice` text COMMENT 'Комментарий к отправке',
  `created` datetime DEFAULT NULL COMMENT 'Время создания',
  `status` int DEFAULT NULL COMMENT 'Статус',
  `step` int DEFAULT NULL COMMENT 'Шаг маршрута',
  PRIMARY KEY (`id`),
  KEY `documentId` (`documentId`),
  KEY `senderUserId` (`senderUserId`),
  KEY `recipientUserId` (`recipientUserId`),
  KEY `notice` (`notice`(255)),
  KEY `created` (`created`),
  KEY `status` (`status`),
  KEY `step` (`step`)
) ENGINE=InnoDB AUTO_INCREMENT=19 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_routs`
--

DROP TABLE IF EXISTS `crm_routs`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_routs` (
  `id` int NOT NULL AUTO_INCREMENT,
  `recipientRoleId` int DEFAULT NULL COMMENT 'Група пользователей для получения',
  `recipientUserId` int DEFAULT NULL COMMENT 'Конкретный пользователь для получения',
  `created` datetime DEFAULT NULL COMMENT 'Время создания маршрута',
  `updated` datetime DEFAULT NULL COMMENT 'Время изменения маршрута',
  `status` int DEFAULT NULL COMMENT 'Статус маршрута',
  `step` int DEFAULT NULL COMMENT 'Шаг маршрута',
  `typeId` int DEFAULT NULL COMMENT 'Идентификатор типа файла',
  PRIMARY KEY (`id`),
  KEY `recipientRoleId` (`recipientRoleId`),
  KEY `recipientUserId` (`recipientUserId`),
  KEY `created` (`created`),
  KEY `updated` (`updated`),
  KEY `status` (`status`),
  KEY `step` (`step`),
  KEY `typeId` (`typeId`)
) ENGINE=InnoDB AUTO_INCREMENT=59 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_services`
--

DROP TABLE IF EXISTS `crm_services`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_services` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `categoryId` int NOT NULL COMMENT 'Категория',
  `name` text,
  `code` varchar(255) DEFAULT NULL,
  `description` text NOT NULL,
  `unit` varchar(255) NOT NULL COMMENT 'Единица измерения',
  `cost` decimal(12,2) NOT NULL COMMENT 'Базовая цена',
  `cableEval` int NOT NULL DEFAULT '0' COMMENT 'Считать метраж кабеля',
  `auto` int NOT NULL DEFAULT '0' COMMENT 'Автовычисление',
  `relation` int NOT NULL DEFAULT '0' COMMENT 'Зависимость',
  `crossEval` int NOT NULL DEFAULT '0' COMMENT 'Вычислять кросс',
  `connectionBuildings` int NOT NULL DEFAULT '0' COMMENT 'Структуры связи',
  `buildingsCountEval` int NOT NULL DEFAULT '0' COMMENT 'Вычислять кол-во зданий',
  `status` tinyint(1) NOT NULL DEFAULT '1',
  `userId` int NOT NULL,
  `dateTime` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `categoryId` (`categoryId`),
  KEY `name` (`name`(255)),
  KEY `code` (`code`),
  KEY `description` (`description`(255)),
  KEY `unit` (`unit`),
  KEY `cost` (`cost`),
  KEY `cableEval` (`cableEval`),
  KEY `auto` (`auto`),
  KEY `relation` (`relation`),
  KEY `crossEval` (`crossEval`),
  KEY `connectionBuildings` (`connectionBuildings`),
  KEY `buildingsCountEval` (`buildingsCountEval`),
  KEY `status` (`status`),
  CONSTRAINT `crm_services_ibfk_1` FOREIGN KEY (`categoryId`) REFERENCES `crm_servicesCategories` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=1790 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_servicesCategories`
--

DROP TABLE IF EXISTS `crm_servicesCategories`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_servicesCategories` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `name` varchar(255) NOT NULL COMMENT 'Категория',
  PRIMARY KEY (`id`),
  KEY `name` (`name`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_servicesMaterials`
--

DROP TABLE IF EXISTS `crm_servicesMaterials`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_servicesMaterials` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `serviceId` int NOT NULL COMMENT 'Услуга',
  `materialId` int NOT NULL COMMENT 'Материал',
  `count` float NOT NULL COMMENT 'Количество',
  `ceil` int NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`),
  KEY `materialId` (`materialId`),
  KEY `serviceId` (`serviceId`),
  KEY `count` (`count`),
  KEY `ceil` (`ceil`),
  CONSTRAINT `crm_servicesMaterials_ibfk_1` FOREIGN KEY (`materialId`) REFERENCES `crm_materials` (`id`),
  CONSTRAINT `crm_servicesMaterials_ibfk_2` FOREIGN KEY (`serviceId`) REFERENCES `crm_services` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=246 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_settings`
--

DROP TABLE IF EXISTS `crm_settings`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_settings` (
  `id` int NOT NULL AUTO_INCREMENT,
  `userId` int NOT NULL,
  `set1` text NOT NULL,
  `set2` text NOT NULL,
  `set3` text NOT NULL,
  `set4` int NOT NULL,
  `set5` int NOT NULL,
  `set6` int NOT NULL,
  `set7` int NOT NULL,
  `set8` int NOT NULL,
  `set9` int NOT NULL,
  `set10` int NOT NULL,
  `set11` int NOT NULL,
  `set12` int NOT NULL,
  `set13` int NOT NULL,
  `set14` int NOT NULL,
  `set15` int NOT NULL,
  `set16` int NOT NULL,
  `set17` int NOT NULL,
  `set18` int NOT NULL,
  `set19` int NOT NULL,
  `set20` int NOT NULL,
  `set21` int NOT NULL,
  `set22` int NOT NULL COMMENT 'CEO',
  `set23` int NOT NULL COMMENT 'CTO',
  `set24` int NOT NULL,
  `set25` int NOT NULL,
  `set26` int NOT NULL,
  `set27` int NOT NULL,
  `set28` int NOT NULL,
  `set29` int NOT NULL,
  `set30` decimal(3,2) NOT NULL,
  `set31` int NOT NULL,
  `set32` int NOT NULL,
  `set33` int NOT NULL,
  `set34` int NOT NULL,
  `set35` int NOT NULL,
  `set36` text NOT NULL,
  `set37` json NOT NULL,
  `set38` json NOT NULL,
  `set39` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `set1` (`set1`(255)),
  KEY `set2` (`set2`(255)),
  KEY `set3` (`set3`(255)),
  KEY `set4` (`set4`),
  KEY `set5` (`set5`),
  KEY `set6` (`set6`),
  KEY `set7` (`set7`),
  KEY `set8` (`set8`),
  KEY `set9` (`set9`),
  KEY `set10` (`set10`),
  KEY `set11` (`set11`),
  KEY `set12` (`set12`),
  KEY `set13` (`set13`),
  KEY `set14` (`set14`),
  KEY `set15` (`set15`),
  KEY `set16` (`set16`),
  KEY `set17` (`set17`),
  KEY `set18` (`set18`),
  KEY `set19` (`set19`),
  KEY `set20` (`set20`),
  KEY `set21` (`set21`),
  KEY `set22` (`set22`),
  KEY `set23` (`set23`),
  KEY `set24` (`set24`),
  KEY `set25` (`set25`),
  KEY `set26` (`set26`),
  KEY `set27` (`set27`),
  KEY `set28` (`set28`),
  KEY `set29` (`set29`),
  KEY `set30` (`set30`),
  KEY `set31` (`set31`),
  KEY `set32` (`set32`),
  KEY `set33` (`set33`),
  KEY `set34` (`set34`),
  KEY `set35` (`set35`),
  KEY `set36` (`set36`(255))
) ENGINE=InnoDB AUTO_INCREMENT=48 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_sketches`
--

DROP TABLE IF EXISTS `crm_sketches`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_sketches` (
  `id` int NOT NULL AUTO_INCREMENT,
  `projectId` int NOT NULL,
  `date` datetime NOT NULL,
  `dateReady` datetime DEFAULT NULL COMMENT 'готовность проработки',
  `customer` text NOT NULL,
  `regulations` int NOT NULL,
  `status` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `projectId` (`projectId`),
  KEY `date` (`date`),
  KEY `dateReady` (`dateReady`),
  KEY `customer` (`customer`(255)),
  KEY `regulations` (`regulations`),
  KEY `status` (`status`)
) ENGINE=InnoDB AUTO_INCREMENT=680 DEFAULT CHARSET=utf8mb3 COMMENT='Эскизы';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_smeta`
--

DROP TABLE IF EXISTS `crm_smeta`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_smeta` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `smetaTemplateId` int NOT NULL COMMENT 'Шаблон',
  `itemCode` text COMMENT 'Код номенклатуры',
  `serviceId` int NOT NULL COMMENT 'Услуга',
  `cost` decimal(12,2) NOT NULL COMMENT 'Цена (с НДС)',
  `minVolume` int NOT NULL COMMENT 'Минимальный объем',
  `unit` varchar(50) DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `smetaTemplateId` (`smetaTemplateId`),
  KEY `itemCode` (`itemCode`(255)),
  KEY `serviceId` (`serviceId`),
  KEY `cost` (`cost`),
  KEY `minVolume` (`minVolume`),
  KEY `unit` (`unit`),
  CONSTRAINT `crm_smeta_ibfk_1` FOREIGN KEY (`smetaTemplateId`) REFERENCES `crm_smetaTemplates` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=70993 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_smetaCalcSaves`
--

DROP TABLE IF EXISTS `crm_smetaCalcSaves`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_smetaCalcSaves` (
  `id` int NOT NULL AUTO_INCREMENT,
  `userId` int DEFAULT NULL,
  `JSON` text NOT NULL,
  `HTML` text NOT NULL,
  `dateTime` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `JSON` (`JSON`(255)),
  KEY `HTML` (`HTML`(255)),
  KEY `dateTime` (`dateTime`)
) ENGINE=InnoDB AUTO_INCREMENT=6080 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_smetaCoefficients`
--

DROP TABLE IF EXISTS `crm_smetaCoefficients`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_smetaCoefficients` (
  `id` int NOT NULL AUTO_INCREMENT,
  `code` varchar(255) NOT NULL,
  `title` text NOT NULL,
  `coefficient` float NOT NULL DEFAULT '1',
  PRIMARY KEY (`id`),
  KEY `code` (`code`),
  KEY `title` (`title`(255)),
  KEY `coefficient` (`coefficient`)
) ENGINE=InnoDB AUTO_INCREMENT=24 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_smetaHistory`
--

DROP TABLE IF EXISTS `crm_smetaHistory`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_smetaHistory` (
  `id` int NOT NULL AUTO_INCREMENT,
  `smetaTemplateId` int NOT NULL DEFAULT '0',
  `field` varchar(255) NOT NULL DEFAULT '0',
  `userId` int NOT NULL DEFAULT '0',
  `oldValue` varchar(255) NOT NULL DEFAULT '0',
  `newValue` varchar(255) NOT NULL DEFAULT '0',
  `created` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `serviceId` int NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`) USING BTREE,
  KEY `smetaTemplateId` (`smetaTemplateId`),
  KEY `field` (`field`),
  KEY `userId` (`userId`),
  KEY `oldValue` (`oldValue`),
  KEY `newValue` (`newValue`),
  KEY `created` (`created`),
  KEY `serviceId` (`serviceId`)
) ENGINE=InnoDB AUTO_INCREMENT=6671 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_smetaMaterialsPricelistTemplates`
--

DROP TABLE IF EXISTS `crm_smetaMaterialsPricelistTemplates`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_smetaMaterialsPricelistTemplates` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `name` varchar(255) NOT NULL COMMENT 'Название',
  `status` int NOT NULL DEFAULT '1',
  `mainTemplate` int NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`),
  KEY `name` (`name`),
  KEY `status` (`status`),
  KEY `mainTemplate` (`mainTemplate`)
) ENGINE=InnoDB AUTO_INCREMENT=15 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_smetaMaterialsPricelists`
--

DROP TABLE IF EXISTS `crm_smetaMaterialsPricelists`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_smetaMaterialsPricelists` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `templateId` int NOT NULL COMMENT 'Шаблон',
  `materialId` int NOT NULL COMMENT 'Материал',
  `rent` float NOT NULL DEFAULT '0',
  `cost` decimal(12,2) NOT NULL COMMENT 'Цена',
  `costUsd` decimal(12,2) NOT NULL DEFAULT '0.00',
  PRIMARY KEY (`id`),
  KEY `templateId` (`templateId`),
  KEY `materialId` (`materialId`),
  KEY `rent` (`rent`),
  KEY `cost` (`cost`),
  KEY `costUsd` (`costUsd`),
  CONSTRAINT `crm_smetaMaterialsPricelists_ibfk_1` FOREIGN KEY (`templateId`) REFERENCES `crm_smetaMaterialsPricelistTemplates` (`id`),
  CONSTRAINT `crm_smetaMaterialsPricelists_ibfk_2` FOREIGN KEY (`materialId`) REFERENCES `crm_materials` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=20821 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_smetaPrice`
--

DROP TABLE IF EXISTS `crm_smetaPrice`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_smetaPrice` (
  `id` int NOT NULL AUTO_INCREMENT,
  `userId` int DEFAULT NULL COMMENT 'Идентификатор пользователя',
  `name` varchar(255) DEFAULT NULL COMMENT 'Название шаблона',
  `pirBuild` int DEFAULT NULL COMMENT 'Проектно-изыскательные работы по зданию (шт.)',
  `pirMgts` int DEFAULT NULL COMMENT 'Проектно-изыскательные работы в МГТС (км)',
  `pirMoscolector` int DEFAULT NULL COMMENT 'Проектно-изыскательные работы в Москоллектор (км)',
  `pirGormost` int DEFAULT NULL COMMENT 'Проектно-изыскательные работы в Гормост (км)',
  `constructionWorks` int DEFAULT NULL COMMENT 'Строительно-монтажные работы, включая материалы (км)',
  `sewerCable` int DEFAULT NULL COMMENT 'Докладка телефонной канализации (км)',
  `cable` int NOT NULL,
  `opricalCross` int NOT NULL,
  `opricalSleeve` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `name` (`name`),
  KEY `pirBuild` (`pirBuild`),
  KEY `pirMgts` (`pirMgts`),
  KEY `pirMoscolector` (`pirMoscolector`),
  KEY `pirGormost` (`pirGormost`),
  KEY `constructionWorks` (`constructionWorks`),
  KEY `sewerCable` (`sewerCable`),
  KEY `cable` (`cable`),
  KEY `opricalCross` (`opricalCross`),
  KEY `opricalSleeve` (`opricalSleeve`)
) ENGINE=InnoDB AUTO_INCREMENT=11 DEFAULT CHARSET=utf8mb3 COMMENT='Таблица старой версии системы';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_smetaTemplates`
--

DROP TABLE IF EXISTS `crm_smetaTemplates`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_smetaTemplates` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `name` varchar(255) NOT NULL COMMENT 'Шаблон',
  `buildingType` int NOT NULL DEFAULT '0' COMMENT 'Тип строительства',
  `bt2` int NOT NULL DEFAULT '0',
  `bt3` int NOT NULL DEFAULT '0',
  `bt4` int NOT NULL DEFAULT '0',
  `bt5` int NOT NULL DEFAULT '0',
  `bt6` int NOT NULL DEFAULT '0',
  `bt7` int NOT NULL DEFAULT '0',
  `bt8` int NOT NULL DEFAULT '0',
  `bt9` int NOT NULL DEFAULT '0',
  `bt10` int NOT NULL DEFAULT '0',
  `status` tinyint(1) NOT NULL DEFAULT '1',
  `clientId` int NOT NULL DEFAULT '0',
  `mainTemplate` int NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`),
  KEY `name` (`name`),
  KEY `buildingType` (`buildingType`),
  KEY `bt2` (`bt2`),
  KEY `bt3` (`bt3`),
  KEY `bt4` (`bt4`),
  KEY `bt5` (`bt5`),
  KEY `bt6` (`bt6`),
  KEY `bt7` (`bt7`),
  KEY `bt8` (`bt8`),
  KEY `bt9` (`bt9`),
  KEY `bt10` (`bt10`),
  KEY `status` (`status`),
  KEY `clientId` (`clientId`),
  KEY `mainTemplate` (`mainTemplate`)
) ENGINE=InnoDB AUTO_INCREMENT=83 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_smetaTemplatesDocuments`
--

DROP TABLE IF EXISTS `crm_smetaTemplatesDocuments`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_smetaTemplatesDocuments` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'id',
  `smetaTemplateId` int NOT NULL COMMENT 'Номер шаблона',
  `fileName` varchar(255) DEFAULT NULL COMMENT 'Имя файла',
  `userId` int DEFAULT NULL COMMENT 'Загрузил',
  `docName` varchar(255) DEFAULT NULL COMMENT 'Файл',
  PRIMARY KEY (`id`) USING BTREE,
  KEY `userId` (`userId`) USING BTREE,
  KEY `smetaTemplateId` (`smetaTemplateId`),
  KEY `fileName` (`fileName`),
  KEY `docName` (`docName`)
) ENGINE=InnoDB AUTO_INCREMENT=10 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_sms`
--

DROP TABLE IF EXISTS `crm_sms`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_sms` (
  `id` int NOT NULL AUTO_INCREMENT,
  `userId` int NOT NULL COMMENT 'Получатель',
  `text` text COMMENT 'Сообщение',
  `messageId` varchar(100) DEFAULT NULL COMMENT 'ID сообщения в CRM',
  `status` int DEFAULT NULL COMMENT 'Статус',
  `updated` timestamp NULL DEFAULT NULL COMMENT 'Обновлено',
  `created` datetime NOT NULL COMMENT 'Создано',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `messageId` (`messageId`),
  KEY `text` (`text`(255)),
  KEY `status` (`status`),
  KEY `updated` (`updated`),
  KEY `created` (`created`)
) ENGINE=InnoDB AUTO_INCREMENT=12591 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_startedtask`
--

DROP TABLE IF EXISTS `crm_startedtask`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_startedtask` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'id',
  `userId` int NOT NULL COMMENT 'Пользователь',
  `role` int NOT NULL COMMENT 'Роль',
  `projectId` int NOT NULL COMMENT 'Ид проекта',
  `optionId` int NOT NULL COMMENT 'Номер задачи в системе',
  `task` int NOT NULL COMMENT 'Задача',
  `started` datetime DEFAULT NULL COMMENT 'Время начала',
  `delegate` int NOT NULL COMMENT 'Делегирование',
  `delegateUser` int DEFAULT NULL COMMENT 'Кому делег.',
  `delegateDate` datetime DEFAULT NULL COMMENT 'Дата делегирования',
  `completed` int NOT NULL COMMENT 'Отметка о завершении',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `task` (`task`),
  KEY `delegateUser` (`delegateUser`),
  KEY `projectId` (`projectId`),
  KEY `role` (`role`),
  KEY `optionId` (`optionId`),
  KEY `started` (`started`),
  KEY `delegate` (`delegate`),
  KEY `delegateDate` (`delegateDate`),
  KEY `completed` (`completed`),
  CONSTRAINT `crm_startedtask_ibfk_1` FOREIGN KEY (`userId`) REFERENCES `crm_user` (`id`),
  CONSTRAINT `crm_startedtask_ibfk_2` FOREIGN KEY (`task`) REFERENCES `crm_projectsOptionsList` (`id`),
  CONSTRAINT `crm_startedtask_ibfk_3` FOREIGN KEY (`delegateUser`) REFERENCES `crm_user` (`id`),
  CONSTRAINT `crm_startedtask_ibfk_4` FOREIGN KEY (`projectId`) REFERENCES `crm_projects` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=48307 DEFAULT CHARSET=utf8mb3 COMMENT='Таблица времени начала выполнения задач';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_surveyQuestions`
--

DROP TABLE IF EXISTS `crm_surveyQuestions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_surveyQuestions` (
  `id` int NOT NULL AUTO_INCREMENT,
  `questions` varchar(255) NOT NULL,
  `userId` int NOT NULL,
  `dateTime` datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `isActive` tinyint(1) DEFAULT '1',
  PRIMARY KEY (`id`),
  KEY `idx_userId` (`userId`),
  KEY `questions` (`questions`),
  KEY `dateTime` (`dateTime`),
  KEY `isActive` (`isActive`)
) ENGINE=InnoDB AUTO_INCREMENT=13 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_surveyResults`
--

DROP TABLE IF EXISTS `crm_surveyResults`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_surveyResults` (
  `id` int NOT NULL AUTO_INCREMENT,
  `projectsId` int NOT NULL,
  `managerId` int NOT NULL,
  `answers` json NOT NULL,
  `dateTime` datetime NOT NULL,
  `accessKey` varchar(20) NOT NULL,
  `answers_index` varchar(255) GENERATED ALWAYS AS (json_unquote(json_extract(`answers`,_utf8mb3'$.path'))) STORED,
  PRIMARY KEY (`id`),
  KEY `projectsId` (`projectsId`),
  KEY `managerId` (`managerId`),
  KEY `answers_index` (`answers_index`),
  KEY `dateTime` (`dateTime`),
  KEY `accessKey` (`accessKey`)
) ENGINE=InnoDB AUTO_INCREMENT=50 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_taskClientAverageTime`
--

DROP TABLE IF EXISTS `crm_taskClientAverageTime`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_taskClientAverageTime` (
  `id` int NOT NULL AUTO_INCREMENT,
  `taskId` int DEFAULT NULL,
  `clientId` int DEFAULT NULL,
  `individualTime` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `clientId` (`clientId`),
  KEY `crm_taskClientAverageTime_ibfk_3` (`taskId`),
  KEY `individualTime` (`individualTime`),
  CONSTRAINT `crm_taskClientAverageTime_ibfk_2` FOREIGN KEY (`clientId`) REFERENCES `crm_client` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `crm_taskClientAverageTime_ibfk_3` FOREIGN KEY (`taskId`) REFERENCES `crm_projectsOptionsList` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=261495 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_taskFailureReason`
--

DROP TABLE IF EXISTS `crm_taskFailureReason`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_taskFailureReason` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `title` varchar(255) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_crm_taskFailureReason_title` (`title`)
) ENGINE=InnoDB AUTO_INCREMENT=9 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_taskHistory`
--

DROP TABLE IF EXISTS `crm_taskHistory`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_taskHistory` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `taskId` int unsigned NOT NULL,
  `userId` int NOT NULL,
  `action` varchar(32) NOT NULL,
  `oldStatus` tinyint DEFAULT NULL,
  `newStatus` tinyint DEFAULT NULL,
  `comment` text,
  `createdAt` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `idx_th_task` (`taskId`),
  KEY `idx_th_user` (`userId`),
  CONSTRAINT `fk_th_task` FOREIGN KEY (`taskId`) REFERENCES `crm_tasks` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_th_user` FOREIGN KEY (`userId`) REFERENCES `crm_user` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=21 DEFAULT CHARSET=utf8mb3 COMMENT='История действий по заявкам';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_taskStatistic`
--

DROP TABLE IF EXISTS `crm_taskStatistic`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_taskStatistic` (
  `id` int NOT NULL AUTO_INCREMENT,
  `userId` int NOT NULL,
  `started` int DEFAULT NULL,
  `current` int DEFAULT NULL,
  `inWork` int DEFAULT NULL,
  `end` int DEFAULT NULL,
  `fix` int DEFAULT NULL,
  `assign` int DEFAULT NULL,
  `review` int DEFAULT NULL,
  `visa` int DEFAULT NULL,
  `forChecking` int DEFAULT NULL,
  `taskMgts` int NOT NULL,
  `taskColl` int NOT NULL,
  `taskBridge` int NOT NULL,
  `taskMggt` int NOT NULL,
  `mounting` int NOT NULL,
  `spike` int NOT NULL,
  `earthen` int NOT NULL,
  `accept` int NOT NULL,
  `projWork` int NOT NULL,
  `projWorkRD` int NOT NULL,
  `projWorkID` int NOT NULL,
  `checkingDoc` int NOT NULL,
  `dateTime` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `started` (`started`),
  KEY `current` (`current`),
  KEY `inWork` (`inWork`),
  KEY `end` (`end`),
  KEY `fix` (`fix`),
  KEY `assign` (`assign`),
  KEY `review` (`review`),
  KEY `visa` (`visa`),
  KEY `forChecking` (`forChecking`),
  KEY `taskMgts` (`taskMgts`),
  KEY `taskColl` (`taskColl`),
  KEY `taskBridge` (`taskBridge`),
  KEY `taskMggt` (`taskMggt`),
  KEY `mounting` (`mounting`),
  KEY `spike` (`spike`),
  KEY `earthen` (`earthen`),
  KEY `accept` (`accept`),
  KEY `projWork` (`projWork`),
  KEY `projWorkRD` (`projWorkRD`),
  KEY `projWorkID` (`projWorkID`),
  KEY `checkingDoc` (`checkingDoc`),
  KEY `dateTime` (`dateTime`),
  CONSTRAINT `crm_taskStatistic_ibfk_1` FOREIGN KEY (`userId`) REFERENCES `crm_user` (`id`) ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=15253 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_taskTypeGroup`
--

DROP TABLE IF EXISTS `crm_taskTypeGroup`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_taskTypeGroup` (
  `taskTypeId` int NOT NULL,
  `groupNameId` int NOT NULL,
  `managerId` int DEFAULT NULL,
  PRIMARY KEY (`taskTypeId`,`groupNameId`),
  KEY `fk_ttg_group` (`groupNameId`),
  KEY `ix_taskTypeGroup_manager` (`managerId`),
  CONSTRAINT `fk_taskTypeGroup_manager` FOREIGN KEY (`managerId`) REFERENCES `crm_user` (`id`) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT `fk_ttg_group` FOREIGN KEY (`groupNameId`) REFERENCES `crm_projectsOptionsGroupName` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_ttg_type` FOREIGN KEY (`taskTypeId`) REFERENCES `crm_taskTypes` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_taskTypes`
--

DROP TABLE IF EXISTS `crm_taskTypes`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_taskTypes` (
  `id` int NOT NULL AUTO_INCREMENT,
  `title` varchar(255) NOT NULL,
  `createdAt` datetime NOT NULL,
  `updatedAt` datetime NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_crm_taskTypes_title` (`title`)
) ENGINE=InnoDB AUTO_INCREMENT=17 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_taskWidgetGroup`
--

DROP TABLE IF EXISTS `crm_taskWidgetGroup`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_taskWidgetGroup` (
  `widgetId` int unsigned NOT NULL COMMENT 'FK → crm_taskWidgets.id',
  `taskTypeId` int NOT NULL,
  `groupId` int NOT NULL COMMENT 'FK → crm_projectsOptionsGroupName.id',
  PRIMARY KEY (`taskTypeId`,`groupId`,`widgetId`),
  KEY `idx_taskWidgetGroup_taskTypeId` (`taskTypeId`),
  KEY `idx_wid` (`widgetId`),
  KEY `idx_gid` (`groupId`),
  CONSTRAINT `fk_widgetGroup_group` FOREIGN KEY (`groupId`) REFERENCES `crm_projectsOptionsGroupName` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_widgetGroup_widget` FOREIGN KEY (`widgetId`) REFERENCES `crm_taskWidgets` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3 COMMENT='Связка: какой виджет закреплён за какой группой работ';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_taskWidgets`
--

DROP TABLE IF EXISTS `crm_taskWidgets`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_taskWidgets` (
  `id` int unsigned NOT NULL AUTO_INCREMENT COMMENT 'PK',
  `title` varchar(255) NOT NULL COMMENT 'Название виджета',
  `configJson` text NOT NULL COMMENT 'JSON-описание элементов',
  `createdAt` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'stamp создания',
  `updatedAt` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'stamp изменения',
  PRIMARY KEY (`id`),
  KEY `idx_title` (`title`)
) ENGINE=InnoDB AUTO_INCREMENT=52 DEFAULT CHARSET=utf8mb3 COMMENT='Конструкторы виджетов для заявок «В работу»';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_taskWorkMaterial`
--

DROP TABLE IF EXISTS `crm_taskWorkMaterial`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_taskWorkMaterial` (
  `id_taskWork` int NOT NULL,
  `id_material` int NOT NULL,
  `count` float NOT NULL,
  `issued` float NOT NULL COMMENT 'Выдано',
  `used` float NOT NULL DEFAULT '0',
  `status` text NOT NULL,
  PRIMARY KEY (`id_taskWork`,`id_material`),
  KEY `count` (`count`),
  KEY `issued` (`issued`),
  KEY `used` (`used`),
  KEY `status` (`status`(255))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_taskpaused`
--

DROP TABLE IF EXISTS `crm_taskpaused`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_taskpaused` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'id',
  `userId` int NOT NULL COMMENT 'userId',
  `optionId` int NOT NULL COMMENT 'Номер задачи',
  `dateTime` datetime NOT NULL COMMENT 'Время паузы',
  `status` int NOT NULL COMMENT '0 - Pause 1 - Work',
  `comment` text NOT NULL COMMENT 'Комментарий',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `optionId` (`optionId`),
  KEY `dateTime` (`dateTime`),
  KEY `status` (`status`),
  KEY `comment` (`comment`(255))
) ENGINE=InnoDB AUTO_INCREMENT=1017 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_tasks`
--

DROP TABLE IF EXISTS `crm_tasks`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_tasks` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `projectId` int NOT NULL,
  `userId` int NOT NULL,
  `typeId` int NOT NULL,
  `executorId` int DEFAULT NULL,
  `description` text,
  `comment` text,
  `status` tinyint unsigned NOT NULL DEFAULT '1',
  `completeBefore` date DEFAULT NULL,
  `dateTime` datetime NOT NULL,
  `updatedAt` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `idx_crm_tasks_project` (`projectId`),
  KEY `idx_crm_tasks_type` (`typeId`),
  KEY `fk_crm_tasks_user` (`userId`),
  KEY `fk_crm_tasks_exec` (`executorId`),
  CONSTRAINT `fk_crm_tasks_exec` FOREIGN KEY (`executorId`) REFERENCES `crm_user` (`id`) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT `fk_crm_tasks_proj` FOREIGN KEY (`projectId`) REFERENCES `crm_projects` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_crm_tasks_type` FOREIGN KEY (`typeId`) REFERENCES `crm_taskTypes` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_crm_tasks_user` FOREIGN KEY (`userId`) REFERENCES `crm_user` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=10 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_tasksWork`
--

DROP TABLE IF EXISTS `crm_tasksWork`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_tasksWork` (
  `id` int NOT NULL AUTO_INCREMENT,
  `date` datetime NOT NULL,
  `projectId` int NOT NULL,
  `userId` int NOT NULL,
  `time_start` text NOT NULL,
  `time_stop` text NOT NULL,
  `executor` int NOT NULL,
  `executorIsUser` int NOT NULL,
  `comment` tinytext,
  `types` varchar(3) NOT NULL,
  `foreman` varchar(3) NOT NULL,
  `status` text,
  PRIMARY KEY (`id`),
  KEY `date` (`date`),
  KEY `projectId` (`projectId`),
  KEY `userId` (`userId`),
  KEY `time_start` (`time_start`(255)),
  KEY `time_stop` (`time_stop`(255)),
  KEY `executor` (`executor`),
  KEY `executorIsUser` (`executorIsUser`),
  KEY `comment` (`comment`(85)),
  KEY `types` (`types`),
  KEY `foreman` (`foreman`),
  KEY `status` (`status`(255))
) ENGINE=InnoDB AUTO_INCREMENT=241 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_tasksWorkBrigades`
--

DROP TABLE IF EXISTS `crm_tasksWorkBrigades`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_tasksWorkBrigades` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `taskwork_id` int unsigned NOT NULL DEFAULT '0',
  `user_id` int unsigned NOT NULL DEFAULT '0',
  `contractorId` int NOT NULL,
  PRIMARY KEY (`id`) USING BTREE,
  KEY `taskwork_id` (`taskwork_id`),
  KEY `user_id` (`user_id`),
  KEY `contractorId` (`contractorId`)
) ENGINE=InnoDB AUTO_INCREMENT=456 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_techCenters`
--

DROP TABLE IF EXISTS `crm_techCenters`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_techCenters` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `name` varchar(255) NOT NULL COMMENT 'Название ТЦ',
  `post1` varchar(255) NOT NULL COMMENT 'Должность 1',
  `chief1` varchar(255) NOT NULL COMMENT 'Начальник ТЦ',
  `post2` varchar(255) NOT NULL COMMENT 'Должность 2',
  `chief2` varchar(255) NOT NULL COMMENT 'Начальник сектора ЦТУ ДОПиК',
  `post3` varchar(255) NOT NULL COMMENT 'Должность 3',
  `chief3` varchar(255) NOT NULL COMMENT 'Начальник ОПР ОАО "МГТС"',
  PRIMARY KEY (`id`),
  KEY `name` (`name`),
  KEY `post1` (`post1`),
  KEY `chief1` (`chief1`),
  KEY `post2` (`post2`),
  KEY `chief2` (`chief2`),
  KEY `post3` (`post3`),
  KEY `chief3` (`chief3`)
) ENGINE=InnoDB AUTO_INCREMENT=9 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_tgWork`
--

DROP TABLE IF EXISTS `crm_tgWork`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_tgWork` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `userId` int NOT NULL COMMENT 'user ID',
  `status` int NOT NULL DEFAULT '0',
  `telegramId` bigint DEFAULT NULL,
  `projectId` int NOT NULL,
  `optionId` int NOT NULL,
  `wageOutWorking_id` int NOT NULL,
  `request1` text NOT NULL COMMENT 'JSON',
  `time1` int DEFAULT NULL,
  `date1` datetime NOT NULL,
  `location1lat` double NOT NULL,
  `location1long` double NOT NULL,
  `request2` text NOT NULL COMMENT 'JSON',
  `time2` int DEFAULT NULL,
  `date2` datetime NOT NULL,
  `location2lat` double NOT NULL,
  `location2long` double NOT NULL,
  `fulfilled` int NOT NULL,
  `brigade` int NOT NULL,
  `rating` int NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`),
  KEY `projectId` (`projectId`),
  KEY `optionId` (`optionId`),
  KEY `userId` (`userId`),
  KEY `status` (`status`),
  KEY `telegramId` (`telegramId`),
  KEY `wageOutWorking_id` (`wageOutWorking_id`),
  KEY `request1` (`request1`(255)),
  KEY `time1` (`time1`),
  KEY `date1` (`date1`),
  KEY `location1lat` (`location1lat`),
  KEY `location1long` (`location1long`),
  KEY `request2` (`request2`(255)),
  KEY `time2` (`time2`),
  KEY `date2` (`date2`),
  KEY `location2lat` (`location2lat`),
  KEY `location2long` (`location2long`),
  KEY `fulfilled` (`fulfilled`),
  KEY `brigade` (`brigade`)
) ENGINE=InnoDB AUTO_INCREMENT=7218 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_tgWorkHistory`
--

DROP TABLE IF EXISTS `crm_tgWorkHistory`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_tgWorkHistory` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `row_id` int DEFAULT NULL COMMENT 'tgWork row ID',
  `projectId` int NOT NULL COMMENT 'Проект',
  `workerId` int NOT NULL COMMENT 'Сотрудник',
  `oldValue` text COMMENT 'Старое значение',
  `newValue` text COMMENT 'Новое значение',
  `operatorId` int DEFAULT NULL COMMENT 'Сделал изменения',
  `datetime` datetime NOT NULL COMMENT 'Время',
  PRIMARY KEY (`id`),
  KEY `userId` (`workerId`),
  KEY `operatorId` (`operatorId`),
  KEY `projectId` (`projectId`),
  KEY `row_id` (`row_id`),
  KEY `oldValue` (`oldValue`(255)),
  KEY `newValue` (`newValue`(255)),
  KEY `datetime` (`datetime`)
) ENGINE=InnoDB AUTO_INCREMENT=4790 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_updates`
--

DROP TABLE IF EXISTS `crm_updates`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_updates` (
  `id` int NOT NULL AUTO_INCREMENT,
  `projectId` int NOT NULL,
  `historyId` int NOT NULL COMMENT 'ID записи истории',
  `userId` int NOT NULL COMMENT 'Обновление для пользователя',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `projectId` (`projectId`),
  KEY `historyId` (`historyId`)
) ENGINE=InnoDB AUTO_INCREMENT=1095066 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_url`
--

DROP TABLE IF EXISTS `crm_url`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_url` (
  `id` int NOT NULL AUTO_INCREMENT,
  `url` varchar(150) DEFAULT NULL COMMENT 'URL',
  `comment` varchar(255) DEFAULT NULL COMMENT 'Идентификатор пользователя',
  `status` int DEFAULT NULL COMMENT 'Статус',
  PRIMARY KEY (`id`),
  KEY `url` (`url`),
  KEY `comment` (`comment`),
  KEY `status` (`status`)
) ENGINE=InnoDB AUTO_INCREMENT=355 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_urlAccess`
--

DROP TABLE IF EXISTS `crm_urlAccess`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_urlAccess` (
  `id` int NOT NULL AUTO_INCREMENT,
  `urlId` int DEFAULT NULL COMMENT 'Идентификатор url',
  `roleId` int DEFAULT NULL COMMENT 'Идентификатор роли',
  `userId` int DEFAULT NULL COMMENT 'Идентификатор пользователя',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `roleId` (`roleId`),
  KEY `crm_urlAccess_ibfk_1` (`urlId`),
  CONSTRAINT `crm_urlAccess_ibfk_1` FOREIGN KEY (`urlId`) REFERENCES `crm_url` (`id`) ON DELETE CASCADE,
  CONSTRAINT `crm_urlAccess_ibfk_2` FOREIGN KEY (`userId`) REFERENCES `crm_user` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=11880 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_user`
--

DROP TABLE IF EXISTS `crm_user`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_user` (
  `id` int NOT NULL AUTO_INCREMENT,
  `telegramId` bigint DEFAULT NULL,
  `telegramCmd` varchar(255) DEFAULT NULL,
  `telegramSubCmd` varchar(255) DEFAULT NULL,
  `workOnlineId` int NOT NULL DEFAULT '0',
  `onceAccept` int NOT NULL DEFAULT '0',
  `login` varchar(100) NOT NULL,
  `password` varchar(50) NOT NULL,
  `surname` varchar(50) NOT NULL,
  `name` varchar(50) NOT NULL,
  `patronymic` varchar(50) NOT NULL,
  `gender` int NOT NULL DEFAULT '1' COMMENT 'Пол',
  `role` int NOT NULL,
  `chiefId` int DEFAULT NULL,
  `mapRole` tinyint(1) NOT NULL DEFAULT '2',
  `phone` varchar(12) NOT NULL,
  `extensionNumber` int DEFAULT NULL COMMENT 'Внутренний номер',
  `email` varchar(100) DEFAULT NULL,
  `passport` varchar(250) NOT NULL,
  `birthday` date DEFAULT NULL COMMENT 'Дата рождения',
  `address` varchar(250) NOT NULL,
  `comment` text NOT NULL,
  `active` int DEFAULT '1',
  `removeDate` date DEFAULT NULL,
  `createdAt` datetime NOT NULL,
  `activityTime` datetime NOT NULL,
  `photo` varchar(255) DEFAULT NULL COMMENT 'Фото',
  `soundId` int unsigned DEFAULT NULL,
  `soundIdMessage` int DEFAULT NULL,
  `soundFile` varchar(255) DEFAULT NULL,
  `showInWage` int NOT NULL DEFAULT '1',
  `showInTimesheet` int NOT NULL DEFAULT '1',
  `showInWork` int NOT NULL DEFAULT '1',
  `showNotes` varchar(10) NOT NULL DEFAULT 'self',
  `percent` decimal(4,2) NOT NULL,
  `accrualDate` date DEFAULT NULL,
  `rank` int NOT NULL COMMENT 'Ранг',
  PRIMARY KEY (`id`),
  KEY `telegramId` (`telegramId`),
  KEY `telegramCmd` (`telegramCmd`),
  KEY `telegramSubCmd` (`telegramSubCmd`),
  KEY `workOnlineId` (`workOnlineId`),
  KEY `onceAccept` (`onceAccept`),
  KEY `login` (`login`),
  KEY `password` (`password`),
  KEY `surname` (`surname`),
  KEY `name` (`name`),
  KEY `patronymic` (`patronymic`),
  KEY `gender` (`gender`),
  KEY `role` (`role`),
  KEY `mapRole` (`mapRole`),
  KEY `phone` (`phone`),
  KEY `extensionNumber` (`extensionNumber`),
  KEY `email` (`email`),
  KEY `passport` (`passport`),
  KEY `birthday` (`birthday`),
  KEY `address` (`address`),
  KEY `comment` (`comment`(255)),
  KEY `active` (`active`),
  KEY `removeDate` (`removeDate`),
  KEY `createdAt` (`createdAt`),
  KEY `activityTime` (`activityTime`),
  KEY `photo` (`photo`),
  KEY `soundId` (`soundId`),
  KEY `soundIdMessage` (`soundIdMessage`),
  KEY `soundFile` (`soundFile`),
  KEY `showInWage` (`showInWage`),
  KEY `showInTimesheet` (`showInTimesheet`),
  KEY `showInWork` (`showInWork`),
  KEY `showNotes` (`showNotes`),
  KEY `percent` (`percent`),
  KEY `accrualDate` (`accrualDate`),
  KEY `rank` (`rank`),
  CONSTRAINT `crm_user_ibfk_1` FOREIGN KEY (`role`) REFERENCES `crm_roles` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB AUTO_INCREMENT=173 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_userOnboardingProgress`
--

DROP TABLE IF EXISTS `crm_userOnboardingProgress`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_userOnboardingProgress` (
  `id` int NOT NULL AUTO_INCREMENT,
  `userId` int NOT NULL,
  `currentStep` int NOT NULL DEFAULT '1',
  `completed` tinyint(1) NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`),
  KEY `idx_userOnboardingProgress_userId` (`userId`)
) ENGINE=InnoDB AUTO_INCREMENT=21 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_vacancies`
--

DROP TABLE IF EXISTS `crm_vacancies`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_vacancies` (
  `id` int NOT NULL AUTO_INCREMENT,
  `title` varchar(255) NOT NULL,
  `qualitiesId` json NOT NULL,
  `testTime` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `title` (`title`),
  KEY `testTime` (`testTime`)
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_values`
--

DROP TABLE IF EXISTS `crm_values`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_values` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(255) NOT NULL,
  `value` varchar(255) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `name` (`name`),
  KEY `value` (`value`)
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_vols`
--

DROP TABLE IF EXISTS `crm_vols`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_vols` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `clientId` int unsigned NOT NULL,
  `docHtml` text NOT NULL,
  `fullHtml` text NOT NULL COMMENT 'additional column',
  PRIMARY KEY (`id`),
  KEY `clientId` (`clientId`),
  KEY `docHtml` (`docHtml`(255)),
  KEY `fullHtml` (`fullHtml`(255))
) ENGINE=InnoDB AUTO_INCREMENT=11 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_volsObjects`
--

DROP TABLE IF EXISTS `crm_volsObjects`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_volsObjects` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `clientId` int unsigned DEFAULT NULL,
  `object` text,
  `smetaMeters` float unsigned NOT NULL DEFAULT '0',
  `factMeters` float unsigned NOT NULL DEFAULT '0',
  `buildingOver` int unsigned NOT NULL DEFAULT '1',
  PRIMARY KEY (`id`),
  KEY `clientId` (`clientId`),
  KEY `object` (`object`(255)),
  KEY `smetaMeters` (`smetaMeters`),
  KEY `factMeters` (`factMeters`),
  KEY `buildingOver` (`buildingOver`)
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_wageColumnsAccess`
--

DROP TABLE IF EXISTS `crm_wageColumnsAccess`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_wageColumnsAccess` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `userId` int unsigned DEFAULT NULL,
  `roleId` int unsigned DEFAULT NULL,
  `edit` int NOT NULL,
  `paySheetBtn` int NOT NULL DEFAULT '0',
  `rules1` int unsigned NOT NULL,
  `rules2` int unsigned NOT NULL,
  `rules3` int unsigned NOT NULL,
  `rules4` int unsigned NOT NULL,
  `rules5` int unsigned NOT NULL,
  `rules6` int unsigned NOT NULL,
  `rules7` int unsigned NOT NULL,
  `rules8` int unsigned NOT NULL,
  `rules9` tinyint unsigned NOT NULL,
  `rules10` tinyint unsigned NOT NULL,
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `roleId` (`roleId`),
  KEY `edit` (`edit`),
  KEY `paySheetBtn` (`paySheetBtn`),
  KEY `rules1` (`rules1`),
  KEY `rules2` (`rules2`),
  KEY `rules3` (`rules3`),
  KEY `rules4` (`rules4`),
  KEY `rules5` (`rules5`),
  KEY `rules6` (`rules6`),
  KEY `rules7` (`rules7`),
  KEY `rules8` (`rules8`),
  KEY `rules9` (`rules9`),
  KEY `rules10` (`rules10`)
) ENGINE=InnoDB AUTO_INCREMENT=2273 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_wageHistory`
--

DROP TABLE IF EXISTS `crm_wageHistory`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_wageHistory` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `wageid` int unsigned NOT NULL,
  `userId` int unsigned NOT NULL,
  `comment` varchar(255) NOT NULL,
  `date` datetime NOT NULL,
  `field` tinytext NOT NULL,
  `oldValue` varchar(255) NOT NULL,
  `newValue` varchar(255) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `wageid` (`wageid`),
  KEY `comment` (`comment`),
  KEY `date` (`date`),
  KEY `field` (`field`(85)),
  KEY `oldValue` (`oldValue`),
  KEY `newValue` (`newValue`)
) ENGINE=InnoDB AUTO_INCREMENT=1453 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_wageOutWorking`
--

DROP TABLE IF EXISTS `crm_wageOutWorking`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_wageOutWorking` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `projectId` int unsigned NOT NULL DEFAULT '0',
  `userId` int NOT NULL,
  `date` date NOT NULL,
  `time1` varchar(5) NOT NULL,
  `time2` varchar(5) NOT NULL,
  `hoursN` varchar(6) NOT NULL DEFAULT '00:00',
  `hoursP` varchar(6) NOT NULL DEFAULT '00:00',
  `hoursTotal` varchar(6) NOT NULL DEFAULT '00:00',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `projectId` (`projectId`),
  KEY `date` (`date`),
  KEY `time1` (`time1`),
  KEY `time2` (`time2`),
  KEY `hoursN` (`hoursN`),
  KEY `hoursP` (`hoursP`),
  KEY `hoursTotal` (`hoursTotal`)
) ENGINE=InnoDB AUTO_INCREMENT=104128 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_wagePaymentsEditAccess`
--

DROP TABLE IF EXISTS `crm_wagePaymentsEditAccess`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_wagePaymentsEditAccess` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `userId` int unsigned DEFAULT NULL,
  `roleId` int unsigned DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `roleId` (`roleId`)
) ENGINE=InnoDB AUTO_INCREMENT=17 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_wageTimesheet`
--

DROP TABLE IF EXISTS `crm_wageTimesheet`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_wageTimesheet` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `userId` int NOT NULL,
  `date` date NOT NULL COMMENT 'Дата',
  `type` int NOT NULL DEFAULT '1' COMMENT 'Р, П, Х, Б, О',
  `hours` int NOT NULL DEFAULT '0' COMMENT 'Количество отработанных часов в день',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `date` (`date`),
  KEY `type` (`type`),
  KEY `hours` (`hours`),
  CONSTRAINT `crm_wageTimesheet_ibfk_1` FOREIGN KEY (`userId`) REFERENCES `crm_user` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=64945 DEFAULT CHARSET=utf8mb3 COMMENT='Календарь';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_wageTimesheetEditAccess`
--

DROP TABLE IF EXISTS `crm_wageTimesheetEditAccess`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_wageTimesheetEditAccess` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `userA` int unsigned DEFAULT NULL,
  `roleA` int unsigned DEFAULT NULL,
  `userId` int unsigned DEFAULT NULL,
  `roleId` int unsigned DEFAULT NULL,
  `edit` int NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `roleId` (`roleId`),
  KEY `userA` (`userA`),
  KEY `roleA` (`roleA`),
  KEY `edit` (`edit`)
) ENGINE=InnoDB AUTO_INCREMENT=12181 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_wages`
--

DROP TABLE IF EXISTS `crm_wages`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_wages` (
  `id` int NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `month` varchar(7) NOT NULL COMMENT 'Месяц',
  `userId` int NOT NULL COMMENT 'Сотрудник',
  `salary` int NOT NULL DEFAULT '0' COMMENT 'Оклад',
  `type` int NOT NULL DEFAULT '1' COMMENT 'Переработка/Выработка',
  `norm` int NOT NULL DEFAULT '0' COMMENT 'Норма',
  `meters` int NOT NULL DEFAULT '0' COMMENT 'Выработка метров',
  `metersAward` int NOT NULL DEFAULT '0' COMMENT 'Премия за выработку',
  `bank1` int NOT NULL DEFAULT '0' COMMENT 'Банк №1',
  `bank2` int NOT NULL DEFAULT '0' COMMENT 'Банк №2',
  `bank3` int NOT NULL COMMENT 'Транспортные',
  `award` int NOT NULL DEFAULT '0' COMMENT 'Премия',
  `payment` int NOT NULL DEFAULT '0',
  `mobileLimit` int unsigned NOT NULL DEFAULT '0',
  `mobileExpense` int unsigned NOT NULL DEFAULT '0' COMMENT 'Штрафы',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `month` (`month`),
  KEY `salary` (`salary`),
  KEY `type` (`type`),
  KEY `norm` (`norm`),
  KEY `meters` (`meters`),
  KEY `metersAward` (`metersAward`),
  KEY `bank1` (`bank1`),
  KEY `bank2` (`bank2`),
  KEY `bank3` (`bank3`),
  KEY `award` (`award`),
  KEY `payment` (`payment`),
  KEY `mobileLimit` (`mobileLimit`),
  KEY `mobileExpense` (`mobileExpense`),
  CONSTRAINT `crm_wages_ibfk_1` FOREIGN KEY (`userId`) REFERENCES `crm_user` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=13015 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_warehouse`
--

DROP TABLE IF EXISTS `crm_warehouse`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_warehouse` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `materialId` int unsigned NOT NULL,
  `count` float NOT NULL DEFAULT '0',
  `criticalCount` float NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`),
  KEY `materialId` (`materialId`),
  KEY `count` (`count`),
  KEY `criticalCount` (`criticalCount`)
) ENGINE=InnoDB AUTO_INCREMENT=659 DEFAULT CHARSET=utf8mb3 COMMENT='Склад';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_warehouseAlerts`
--

DROP TABLE IF EXISTS `crm_warehouseAlerts`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_warehouseAlerts` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `userId` int unsigned DEFAULT NULL,
  `roleId` int unsigned DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `roleId` (`roleId`)
) ENGINE=InnoDB AUTO_INCREMENT=18 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_warehouseDocuments`
--

DROP TABLE IF EXISTS `crm_warehouseDocuments`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_warehouseDocuments` (
  `id` int NOT NULL AUTO_INCREMENT,
  `warehouseHistoryId` int DEFAULT NULL,
  `userId` int DEFAULT NULL,
  `fileName` varchar(255) DEFAULT NULL,
  `docName` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`id`) USING BTREE,
  KEY `warehouseHistoryId` (`warehouseHistoryId`),
  KEY `userId` (`userId`),
  KEY `fileName` (`fileName`),
  KEY `docName` (`docName`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_warehouseHistory`
--

DROP TABLE IF EXISTS `crm_warehouseHistory`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_warehouseHistory` (
  `id` int NOT NULL AUTO_INCREMENT,
  `userId` int NOT NULL,
  `dateTime` datetime NOT NULL,
  `materialId` int NOT NULL,
  `oldValue` float NOT NULL,
  `newValue` float NOT NULL,
  `oldPrice` decimal(10,2) NOT NULL,
  `newPrice` decimal(10,2) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `materialId` (`materialId`),
  KEY `dateTime` (`dateTime`),
  KEY `oldValue` (`oldValue`),
  KEY `newValue` (`newValue`),
  KEY `oldPrice` (`oldPrice`),
  KEY `newPrice` (`newPrice`),
  CONSTRAINT `crm_warehouseHistory_ibfk_1` FOREIGN KEY (`materialId`) REFERENCES `crm_materials` (`id`),
  CONSTRAINT `crm_warehouseHistory_ibfk_2` FOREIGN KEY (`userId`) REFERENCES `crm_user` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=1278 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_warehouseLend`
--

DROP TABLE IF EXISTS `crm_warehouseLend`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_warehouseLend` (
  `id` int NOT NULL AUTO_INCREMENT,
  `userId` int NOT NULL,
  `materialId` int NOT NULL,
  `count` int NOT NULL,
  `whome` varchar(255) NOT NULL,
  `comment` text NOT NULL,
  `date` date NOT NULL,
  `status` int NOT NULL DEFAULT '1',
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `materialId` (`materialId`),
  KEY `count` (`count`),
  KEY `whome` (`whome`),
  KEY `comment` (`comment`(255)),
  KEY `date` (`date`),
  KEY `status` (`status`),
  CONSTRAINT `crm_warehouseLend_ibfk_1` FOREIGN KEY (`userId`) REFERENCES `crm_user` (`id`),
  CONSTRAINT `crm_warehouseLend_ibfk_2` FOREIGN KEY (`materialId`) REFERENCES `crm_materials` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=19 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_warehouseLendHistory`
--

DROP TABLE IF EXISTS `crm_warehouseLendHistory`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_warehouseLendHistory` (
  `id` int NOT NULL AUTO_INCREMENT,
  `lendId` int NOT NULL,
  `text` text NOT NULL,
  `date` date NOT NULL,
  PRIMARY KEY (`id`),
  KEY `lendId` (`lendId`),
  KEY `text` (`text`(255)),
  KEY `date` (`date`),
  CONSTRAINT `crm_warehouseLendHistory_ibfk_1` FOREIGN KEY (`lendId`) REFERENCES `crm_warehouseLend` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=21 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_warehouseMaterialsProjectsHistory`
--

DROP TABLE IF EXISTS `crm_warehouseMaterialsProjectsHistory`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_warehouseMaterialsProjectsHistory` (
  `id` int NOT NULL AUTO_INCREMENT,
  `materialId` int NOT NULL,
  `projectId` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `projectId` (`projectId`),
  KEY `materialId` (`materialId`),
  CONSTRAINT `crm_warehouseMaterialsProjectsHistory_ibfk_1` FOREIGN KEY (`projectId`) REFERENCES `crm_projects` (`id`),
  CONSTRAINT `crm_warehouseMaterialsProjectsHistory_ibfk_2` FOREIGN KEY (`materialId`) REFERENCES `crm_materials` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=3475 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_wikipages`
--

DROP TABLE IF EXISTS `crm_wikipages`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_wikipages` (
  `id` int NOT NULL AUTO_INCREMENT,
  `title` tinytext NOT NULL,
  `text` text NOT NULL,
  PRIMARY KEY (`id`),
  KEY `title` (`title`(85)),
  KEY `text` (`text`(255))
) ENGINE=InnoDB AUTO_INCREMENT=31 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_wikipageshistory`
--

DROP TABLE IF EXISTS `crm_wikipageshistory`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_wikipageshistory` (
  `id` int NOT NULL AUTO_INCREMENT,
  `pageId` int NOT NULL,
  `userId` int NOT NULL,
  `data` datetime NOT NULL,
  `last_title` text NOT NULL,
  `last_text` text NOT NULL,
  PRIMARY KEY (`id`),
  KEY `userId` (`userId`),
  KEY `pageId` (`pageId`),
  KEY `data` (`data`),
  KEY `last_title` (`last_title`(255)),
  KEY `last_text` (`last_text`(255)),
  CONSTRAINT `crm_wikipageshistory_ibfk_1` FOREIGN KEY (`userId`) REFERENCES `crm_user` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=195 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `crm_workCoefficients`
--

DROP TABLE IF EXISTS `crm_workCoefficients`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `crm_workCoefficients` (
  `id` int NOT NULL AUTO_INCREMENT,
  `json` varchar(255) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `json` (`json`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `tbl_migration`
--

DROP TABLE IF EXISTS `tbl_migration`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `tbl_migration` (
  `version` varchar(255) NOT NULL,
  `apply_time` int DEFAULT NULL,
  PRIMARY KEY (`version`),
  KEY `apply_time` (`apply_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!50112 SET @disable_bulk_load = IF (@is_rocksdb_supported, 'SET SESSION rocksdb_bulk_load = @old_rocksdb_bulk_load', 'SET @dummy_rocksdb_bulk_load = 0') */;
/*!50112 PREPARE s FROM @disable_bulk_load */;
/*!50112 EXECUTE s */;
/*!50112 DEALLOCATE PREPARE s */;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2025-07-27  6:59:04
