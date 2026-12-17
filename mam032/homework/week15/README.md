# Professional Training II · Week 15

**Mamun Md Mamunur Rashid** · Student ID **20243120032** · `mam032`

| Assignment | Source | Open after starting Docker | Screenshots |
| --- | --- | --- | --- |
| Exercise 1 | [Portfolio](exercise1/) | [8011](http://127.0.0.1:8011/) | [Full page](evidence/portfolio.png) |
| Exercise 2 | [WordPress](exercise2/) | [8022](http://127.0.0.1:8022/) | [Home](evidence/wordpress-home.png) · [Projects](evidence/wordpress-projects.png) · [Contact](evidence/wordpress-contact.png) |
| Exercise 3 | [StudentDesk](exercise3/) | [8033](http://127.0.0.1:8033/) | [Student records](evidence/studentdesk.png) |
| Homework 5 | [GradeScope](homework5/) | [8055](http://127.0.0.1:8055/) | [Prediction](evidence/gradescope.png) |
| Homework 6 | [FlowDesk](homework6/) | [8066](http://127.0.0.1:8066/) | [Task board](evidence/flowdesk.png) |

## Run the projects

Use Docker with the Compose plugin and Python 3.9 or later for setup. Start each command block from the folder containing this README. The database projects generate local passwords on first use. Keep the generated `.env` with its database volume and keep it private.

### Exercise 1 · Portfolio

```sh
cd exercise1
docker compose up -d --build --wait
```

Nginx serves HTML, CSS and JavaScript on container port 80. Open Home, About, Projects and Contact. Try the project filters. Contact prepares a local message draft and sends no email.

### Exercise 2 · WordPress

```sh
cd exercise2
python3 setup_local.py
docker compose up -d --build --wait
python3 initialize_site.py
```

The installer activates the local theme and creates Home, Projects and Contact. Use the navigation bar to open each page. WordPress connects to MySQL at `db:3306`. The `wordpress_data` volume holds site files and `mysql_data` holds the database. For local administration, use the generated WordPress credentials at [wp-admin](http://127.0.0.1:8022/wp-admin/).

### Exercise 3 · StudentDesk

```sh
cd exercise3
python3 setup_local.py
docker compose up -d --build --wait
```

PHP runs on Apache and connects to MySQL through the service name `db`. The initial table contains three fictional students. Add a student, search by student code, edit the program and save. Refresh to check the change. Open the student again and confirm deletion. The `student_data` volume keeps the records.

### Homework 5 · GradeScope

```sh
cd homework5
docker compose up -d --build --wait
curl -X POST http://127.0.0.1:8055/api/predict \
  -H 'Content-Type: application/json' \
  -d '{"G1":12,"G2":13,"studytime":2,"failures":0,"traveltime":1}'
docker compose logs --tail 10 app
```

FastAPI listens on container port 8000. The example returns **12.9 out of 20**. The model uses two earlier grades, weekly study time, previous failures and travel time to estimate the final mathematics grade. Invalid inputs return HTTP 422. [API documentation](http://127.0.0.1:8055/docs)

The [training script](homework5/train.py) uses 395 mathematics records from P. Cortez, [Student Performance](https://doi.org/10.24432/C5TG7T), UCI Machine Learning Repository (2014), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Five-fold cross-validation on 316 training records selected Ridge over Random Forest. On the remaining 79 records, the mean absolute error was **1.2702** grade points and the root mean squared error was **2.1200**. [Metrics](homework5/model/metrics.json) · [Split](homework5/model/split.json)

The historical data comes from two schools in Portugal. The estimates are for learning and should not decide a student's grade. Docker uses the included trained model. To reproduce training in a separate copy, use Python 3.12, install `requirements.txt` in a virtual environment and run `python train.py`. This downloads the UCI dataset and rewrites the model files.

### Homework 6 · FlowDesk

```sh
cd homework6
python3 setup_local.py
docker compose up -d --build --wait
```

The browser connects to Nginx on host port 8066. Nginx forwards `/api/` requests to `backend:8000`. FastAPI connects to PostgreSQL at `db:5432` on the private `workspace` network. Only the frontend publishes a host port. PostgreSQL stores tasks in the `task_data` volume. [API documentation](http://127.0.0.1:8066/api/docs) · [Database health](http://127.0.0.1:8066/api/health)

A fresh board starts empty. Create a task, edit its priority, move it to Completed, refresh and search for it. Confirm deletion to remove it. The screenshot shows sample tasks created during testing. This local shared board has no login.

## Check the Docker lifecycle

Run these commands inside one project folder. Save a record first for a database project.

```sh
docker compose ps
docker compose logs --tail 10
docker compose stop
docker compose start --wait
docker compose down
docker compose up -d --build --wait
```

Refresh the page after each start. The last two commands replace the containers while keeping the named volumes. Use `docker compose down` when finished. Adding `--volumes` deletes saved data.

## Verification

I tested fresh builds on separate local ports so the running copies could stay online. After both a stop and start and a full container replacement, the portfolio still loaded, all three WordPress pages and an uploaded test file remained, StudentDesk retained a new record, GradeScope returned 12.9 again and FlowDesk kept all five sample tasks.

The following lines are from `docker compose ps --format '{{.Service}} {{.Status}} {{.Ports}}'` after rebuilding the test copies. The extra leading 1 in each host port applies only to those tests.

```text
[exercise1]
website Up 10 seconds (healthy) 127.0.0.1:18011->80/tcp

[exercise2]
db Up 14 seconds (healthy) 3306/tcp, 33060/tcp
wordpress Up 8 seconds (healthy) 127.0.0.1:18022->80/tcp

[exercise3]
app Up 5 seconds (healthy) 127.0.0.1:18033->80/tcp
db Up 11 seconds (healthy) 3306/tcp, 33060/tcp

[homework5]
app Up 5 seconds (healthy) 127.0.0.1:18055->8000/tcp

[homework6]
backend Up 10 seconds (healthy) 8000/tcp
db Up 16 seconds (healthy) 5432/tcp
frontend Up 5 seconds (healthy) 127.0.0.1:18066->80/tcp

[GradeScope request log]
app-1  | INFO:     [local client] - "POST /api/predict HTTP/1.1" 200 OK
```
