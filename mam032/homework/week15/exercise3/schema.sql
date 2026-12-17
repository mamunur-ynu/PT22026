CREATE TABLE IF NOT EXISTS students (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 student_code VARCHAR(20) NOT NULL UNIQUE,
 name VARCHAR(80) NOT NULL,
 email VARCHAR(120) NOT NULL,
 program VARCHAR(80) NOT NULL,
 study_year TINYINT UNSIGNED NOT NULL,
 version INT NOT NULL DEFAULT 1,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 CHECK (study_year BETWEEN 1 AND 6)
);
INSERT INTO students(student_code,name,email,program,study_year) VALUES
 ('DEMO-101','Alex Morgan','alex@example.invalid','Software Engineering',2),
 ('DEMO-102','Sam Rivera','sam@example.invalid','Computer Science',3),
 ('DEMO-103','Taylor Kim','taylor@example.invalid','Information Systems',1);
