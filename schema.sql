CREATE DATABASE IF NOT EXISTS dance_db;
USE dance_db;
CREATE TABLE IF NOT EXISTS coordinator(coordinator_id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(150) NOT NULL, email VARCHAR(150) UNIQUE NOT NULL, phone VARCHAR(255), department VARCHAR(255));
CREATE TABLE IF NOT EXISTS dance_category(category_id INT AUTO_INCREMENT PRIMARY KEY, category_name VARCHAR(150) UNIQUE NOT NULL, description VARCHAR(255));
CREATE TABLE IF NOT EXISTS event(event_id INT AUTO_INCREMENT PRIMARY KEY, event_name VARCHAR(150) NOT NULL, event_date DATE NOT NULL, venue VARCHAR(255) NOT NULL,
  max_participants INT NOT NULL CHECK(max_participants>0),
  coordinator_id INT NOT NULL, category_id INT NOT NULL,
  FOREIGN KEY(coordinator_id) REFERENCES coordinator(coordinator_id),
  FOREIGN KEY(category_id) REFERENCES dance_category(category_id));
CREATE TABLE IF NOT EXISTS participant(participant_id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(150) NOT NULL, age INT CHECK(age BETWEEN 3 AND 100),
  gender VARCHAR(255), email VARCHAR(150) UNIQUE NOT NULL, phone VARCHAR(255), city VARCHAR(255));
CREATE TABLE IF NOT EXISTS registration(registration_id INT AUTO_INCREMENT PRIMARY KEY,
  participant_id INT NOT NULL, event_id INT NOT NULL,
  registration_date DATE NOT NULL DEFAULT (CURRENT_DATE),
  registration_status VARCHAR(20) NOT NULL DEFAULT 'Confirmed' CHECK(registration_status IN('Confirmed','Pending','Cancelled')),
  UNIQUE(participant_id,event_id),
  FOREIGN KEY(participant_id) REFERENCES participant(participant_id),
  FOREIGN KEY(event_id) REFERENCES event(event_id));
CREATE TABLE IF NOT EXISTS judge(judge_id INT AUTO_INCREMENT PRIMARY KEY, judge_name VARCHAR(150) NOT NULL, email VARCHAR(150) UNIQUE, phone VARCHAR(255), specialization VARCHAR(255));
CREATE TABLE IF NOT EXISTS results(result_id INT AUTO_INCREMENT PRIMARY KEY,
  registration_id INT NOT NULL, judge_id INT NOT NULL,
  score DECIMAL(5,2) NOT NULL CHECK(score BETWEEN 0 AND 100), remarks VARCHAR(255), UNIQUE(registration_id,judge_id),
  FOREIGN KEY(registration_id) REFERENCES registration(registration_id),
  FOREIGN KEY(judge_id) REFERENCES judge(judge_id));
DELIMITER $$
DROP TRIGGER IF EXISTS seats_insert;
CREATE TRIGGER seats_insert BEFORE INSERT ON registration FOR EACH ROW
BEGIN
  DECLARE seats INT; DECLARE taken INT;
  IF NEW.registration_status<>'Cancelled' THEN
    SELECT max_participants INTO seats FROM event WHERE event_id=NEW.event_id FOR UPDATE;
    SELECT COUNT(*) INTO taken FROM registration WHERE event_id=NEW.event_id
      AND registration_status<>'Cancelled' FOR SHARE;
    IF taken>=seats THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='This event is full'; END IF;
  END IF;
END$$
DROP TRIGGER IF EXISTS seats_update;
CREATE TRIGGER seats_update BEFORE UPDATE ON registration FOR EACH ROW
BEGIN
  DECLARE seats INT; DECLARE taken INT;
  IF NEW.registration_status<>'Cancelled' THEN
    SELECT max_participants INTO seats FROM event WHERE event_id=NEW.event_id FOR UPDATE;
    SELECT COUNT(*) INTO taken FROM registration WHERE event_id=NEW.event_id
      AND registration_status<>'Cancelled' AND registration_id<>OLD.registration_id FOR SHARE;
    IF taken>=seats THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='This event is full'; END IF;
  END IF;
END$$
DELIMITER ;
CREATE OR REPLACE VIEW leaderboard AS
SELECT e.event_id, e.event_name, p.name, ROUND(AVG(r.score),2) AS average_score,
  RANK() OVER (PARTITION BY e.event_id ORDER BY AVG(r.score) DESC) AS position
FROM results r JOIN registration g USING(registration_id) JOIN participant p USING(participant_id) JOIN event e USING(event_id)
WHERE g.registration_status='Confirmed' GROUP BY g.registration_id;
INSERT IGNORE INTO coordinator VALUES(1,'Asha Rao','asha@example.com','9000000001','Cultural');
INSERT IGNORE INTO dance_category VALUES(1,'Classical','Bharatanatyam, Kathak and more'),(2,'Hip hop','Street styles');
INSERT IGNORE INTO event VALUES(1,'Nritya Solo','2027-02-12','Main Auditorium',30,1,1),(2,'Street Beat','2027-02-13','Open Air Stage',20,1,2);
INSERT IGNORE INTO judge VALUES(1,'Meera Iyer','meera@example.com','9000000002','Classical');
