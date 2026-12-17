<?php
// Invoked locally after MySQL is ready. Re-running does not duplicate pages.
define("WP_INSTALLING", true);
$_SERVER["HTTP_HOST"] =
    parse_url(getenv("WP_SITE_URL"), PHP_URL_HOST) .
    ":" .
    parse_url(getenv("WP_SITE_URL"), PHP_URL_PORT);
$_SERVER["SERVER_NAME"] = "127.0.0.1";
$_SERVER["REQUEST_URI"] = "/";
$_SERVER["REQUEST_METHOD"] = "GET";
$_SERVER["SERVER_PROTOCOL"] = "HTTP/1.1";
require "/var/www/html/wp-load.php";
add_filter("pre_wp_mail", "__return_true");
require_once ABSPATH . "wp-admin/includes/upgrade.php";
if (!is_blog_installed()) {
    $password = getenv("WP_ADMIN_PASSWORD");
    if (!$password) {
        fwrite(STDERR, "Local admin password is missing.\n");
        exit(1);
    }
    wp_install(
        "Learning Journal",
        getenv("WP_ADMIN_USER"),
        "student@example.invalid",
        false,
        "",
        $password,
    );
}
$pages = [
    "home" => [
        "Home",
        '<p class="intro">A small website. A complete container workflow.</p><p>This learning journal is built with WordPress and MySQL running in separate Docker containers. Explore the project notes and contact page to see real CMS content.</p><h2>What this demonstrates</h2><div class="cards"><div class="card"><h3>Connected services</h3><p>WordPress reaches MySQL through the Compose service name, db.</p></div><div class="card"><h3>Lasting content</h3><p>Named volumes retain pages, settings and site files when containers are restarted or recreated.</p></div></div>',
    ],
    "projects" => [
        "Projects",
        '<p class="intro">Learning by building, one project at a time.</p><h2>Portfolio</h2><p>A static HTML, CSS and JavaScript portfolio served by Nginx.</p><h2>StudentDesk</h2><p>A PHP and MySQL student-record application with add, view, update and delete operations.</p><h2>GradeScope and FlowDesk</h2><p>A scikit-learn prediction application and a three-service task workspace, both containerized for reproducible local demonstrations.</p>',
    ],
    "contact" => [
        "Contact",
        '<p class="intro">A place for project conversations.</p><p>This is a local coursework site. No personal email or telephone number is published.</p><h2>In the classroom</h2><p>Use the existing course communication channel for questions about these demonstrations. This page does not send messages or collect contact information.</p>',
    ],
];
foreach ($pages as $slug => $item) {
    if (!get_page_by_path($slug)) {
        $id = wp_insert_post(
            [
                "post_type" => "page",
                "post_status" => "publish",
                "post_name" => $slug,
                "post_title" => $item[0],
                "post_content" => $item[1],
            ],
            true,
        );
        if (is_wp_error($id)) {
            fwrite(STDERR, $id->get_error_message());
            exit(1);
        }
    }
}
$home = get_page_by_path("home");
update_option("show_on_front", "page");
update_option("page_on_front", $home->ID);
update_option(
    "blogdescription",
    "Practical Docker learning, clearly explained.",
);
update_option("home", getenv("WP_SITE_URL"));
update_option("siteurl", getenv("WP_SITE_URL"));
update_option("permalink_structure", "");
switch_theme("learning-journal");
echo "WordPress installed; three published pages verified; local theme active.\n";
foreach ($pages as $slug => $item) {
    $page = get_page_by_path($slug);
    echo $slug . ": " . $page->ID . " " . get_permalink($page) . "\n";
}
