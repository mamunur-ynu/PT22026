<?php
// PDO statements separate SQL syntax from user input.
$path = parse_url($_SERVER["REQUEST_URI"], PHP_URL_PATH);
if (str_starts_with($path, "/api/")) {
    header("Content-Type: application/json; charset=utf-8");
    header("X-Content-Type-Options: nosniff");
    header("Cache-Control: no-store");
    function respond($value, $status = 200)
    {
        http_response_code($status);
        echo json_encode($value, JSON_UNESCAPED_UNICODE);
        exit();
    }
    function invalid($message)
    {
        respond(["detail" => $message], 422);
    }
    try {
        $db = new PDO(
            "mysql:host=" .
                getenv("DB_HOST") .
                ";dbname=" .
                getenv("DB_NAME") .
                ";charset=utf8mb4",
            getenv("DB_USER"),
            getenv("DB_PASSWORD"),
            [
                PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
                PDO::ATTR_EMULATE_PREPARES => false,
                PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
            ],
        );
        if ($path === "/api/health") {
            $db->query("SELECT 1");
            respond([
                "status" => "ok",
                "database" => "connected",
                "driver" => "PDO MySQL",
            ]);
        }
        $method = $_SERVER["REQUEST_METHOD"];
        if ($path === "/api/students" && $method === "GET") {
            $q = $_GET["q"] ?? "";
            if (!is_string($q) || strlen($q) > 240) {
                invalid("Search text is too long.");
            }
            $query = $db->prepare(
                "SELECT * FROM students WHERE name LIKE ? OR student_code LIKE ? OR program LIKE ? ORDER BY id DESC LIMIT 500",
            );
            $query->execute(["%" . $q . "%", "%" . $q . "%", "%" . $q . "%"]);
            respond([
                "students" => $query->fetchAll(),
                "total" => (int) $db
                    ->query("SELECT COUNT(*) FROM students")
                    ->fetchColumn(),
                "limit" => 500,
            ]);
        }
        $id = null;
        if (
            preg_match('#^/api/students/([1-9][0-9]{0,15})$#', $path, $matches)
        ) {
            $id = $matches[1];
        }
        if (
            ($method === "POST" && $path === "/api/students") ||
            ($method === "PUT" && $id !== null)
        ) {
            if (
                !str_starts_with(
                    $_SERVER["CONTENT_TYPE"] ?? "",
                    "application/json",
                )
            ) {
                respond(["detail" => "Send a JSON request."], 415);
            }
            if ((int) ($_SERVER["CONTENT_LENGTH"] ?? 0) > 10000) {
                respond(["detail" => "Request is too large."], 413);
            }
            $data = json_decode(
                file_get_contents("php://input"),
                true,
                32,
                JSON_THROW_ON_ERROR,
            );
            if (!is_array($data)) {
                invalid("Provide a JSON object.");
            }
            foreach (["student_code", "name", "email", "program"] as $key) {
                if (!isset($data[$key]) || !is_string($data[$key])) {
                    invalid("Complete the student fields.");
                }
            }
            $code = strtoupper(trim($data["student_code"]));
            $name = trim($data["name"]);
            $email = trim($data["email"]);
            $program = trim($data["program"]);
            $year = $data["study_year"] ?? null;
            if (!preg_match('/^[A-Z0-9-]{3,20}$/', $code)) {
                invalid(
                    "Use 3–20 letters, numbers or hyphens for the student code.",
                );
            }
            foreach ([[$name, 80], [$program, 80]] as [$value, $max]) {
                if (!$value || preg_match_all("/./us", $value) > $max) {
                    invalid("Name and program must contain 1–80 characters.");
                }
            }
            if (
                strlen($email) > 120 ||
                !filter_var($email, FILTER_VALIDATE_EMAIL)
            ) {
                invalid("Enter a valid email address.");
            }
            if (!is_int($year) || $year < 1 || $year > 6) {
                invalid("Study year must be an integer from 1 to 6.");
            }
            if ($method === "POST") {
                $query = $db->prepare(
                    "INSERT INTO students(student_code,name,email,program,study_year) VALUES(?,?,?,?,?)",
                );
                $query->execute([$code, $name, $email, $program, $year]);
                $id = $db->lastInsertId();
                $status = 201;
            } else {
                $version = $data["version"] ?? 0;
                if (!is_int($version) || $version < 1) {
                    invalid("Provide the current record version.");
                }
                $query = $db->prepare(
                    "UPDATE students SET student_code=?,name=?,email=?,program=?,study_year=?,version=version+1 WHERE id=? AND version=?",
                );
                $query->execute([
                    $code,
                    $name,
                    $email,
                    $program,
                    $year,
                    $id,
                    $version,
                ]);
                if (!$query->rowCount()) {
                    respond(
                        [
                            "detail" =>
                                "Record missing or changed elsewhere. Refresh before editing.",
                        ],
                        409,
                    );
                }
                $status = 200;
            }
            $query = $db->prepare("SELECT * FROM students WHERE id=?");
            $query->execute([$id]);
            respond($query->fetch(), $status);
        }
        if ($id !== null && $method === "DELETE") {
            $version = filter_var(
                $_GET["version"] ?? null,
                FILTER_VALIDATE_INT,
            );
            if (!$version || $version < 1) {
                invalid("Provide the current record version.");
            }
            $query = $db->prepare(
                "DELETE FROM students WHERE id=? AND version=?",
            );
            $query->execute([$id, $version]);
            if (!$query->rowCount()) {
                respond(
                    [
                        "detail" =>
                            "Record missing or changed elsewhere. Refresh before deleting.",
                    ],
                    409,
                );
            }
            http_response_code(204);
            exit();
        }
        respond(["detail" => "Endpoint not found."], 404);
    } catch (JsonException $e) {
        respond(["detail" => "Provide valid JSON."], 422);
    } catch (PDOException $e) {
        if ($e->getCode() === "23000") {
            respond(["detail" => "This student code already exists."], 409);
        }
        respond(["detail" => "Database unavailable. Please try again."], 503);
    }
}
if ($path !== "/" && $path !== "/index.php") {
    http_response_code(404);
    echo "Page not found";
    exit();
}
readfile(__DIR__ . "/page.html");
