FROM php:8.3-apache
RUN docker-php-ext-install pdo_mysql
COPY src /var/www/html
COPY apache.conf /etc/apache2/conf-available/studentdesk.conf
RUN a2enconf studentdesk
EXPOSE 80
HEALTHCHECK --interval=8s --timeout=3s CMD php -r "exit(@file_get_contents('http://127.0.0.1/api/health') === false ? 1 : 0);"
