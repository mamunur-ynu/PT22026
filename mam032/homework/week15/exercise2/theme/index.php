<!doctype html><html <?php language_attributes(); ?>><head><meta charset="<?php bloginfo(
    "charset",
); ?>"><meta name="viewport" content="width=device-width,initial-scale=1"><?php wp_head(); ?></head><body <?php body_class(); ?>><?php wp_body_open(); ?><header><a class="brand" href="<?php echo esc_url(
    home_url("/"),
); ?>">Learning Journal</a><nav aria-label="Main navigation"><?php foreach (
    ["home", "projects", "contact"]
    as $slug
):
    $page = get_page_by_path($slug);
    if ($page): ?><a href="<?php echo esc_url(
    get_permalink($page),
); ?>"><?php echo esc_html($page->post_title); ?></a><?php endif;
endforeach; ?></nav></header><main><p class="eyebrow">EXERCISE 2 · WORDPRESS + MYSQL · DOCKER COMPOSE</p><?php if (
    have_posts()
):
    while (have_posts()):
        the_post(); ?><h1><?php the_title(); ?></h1><div class="content"><?php the_content(); ?></div><?php
    endwhile;
endif; ?></main><footer>A local WordPress learning site. Pages and settings live in MySQL; files live in a Docker volume.</footer><?php wp_footer(); ?></body></html>
