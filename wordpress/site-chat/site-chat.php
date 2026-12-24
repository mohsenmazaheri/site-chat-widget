<?php
/**
 * Plugin Name: Site Chat
 * Description: Adds the site-chat-widget customer assistant to every public page.
 * Version: 0.1.0
 * Requires at least: 6.0
 * Requires PHP: 7.4
 * License: MIT
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

const SITE_CHAT_OPTION = 'site_chat_settings';

function site_chat_settings() {
	$defaults = array(
		'server' => '',
		'title'  => '',
		'color'  => '#1f5d4c',
		'lang'   => 'fa',
	);
	return wp_parse_args( get_option( SITE_CHAT_OPTION, array() ), $defaults );
}

function site_chat_sanitize( $input ) {
	$input = is_array( $input ) ? $input : array();
	$color = sanitize_hex_color( $input['color'] ?? '' );
	return array(
		'server' => untrailingslashit( esc_url_raw( $input['server'] ?? '', array( 'https', 'http' ) ) ),
		'title'  => sanitize_text_field( $input['title'] ?? '' ),
		'color'  => $color ? $color : '#1f5d4c',
		'lang'   => 'en' === ( $input['lang'] ?? '' ) ? 'en' : 'fa',
	);
}

add_action( 'admin_init', function () {
	register_setting( 'site_chat', SITE_CHAT_OPTION, array( 'sanitize_callback' => 'site_chat_sanitize' ) );
} );

add_action( 'admin_menu', function () {
	add_options_page( 'Site Chat', 'Site Chat', 'manage_options', 'site-chat', 'site_chat_page' );
} );

function site_chat_page() {
	$s = site_chat_settings();
	?>
	<div class="wrap">
		<h1>Site Chat</h1>
		<form method="post" action="options.php">
			<?php settings_fields( 'site_chat' ); ?>
			<table class="form-table" role="presentation">
				<tr>
					<th><label for="sc-server">Chat server URL</label></th>
					<td>
						<input id="sc-server" class="regular-text" type="url" placeholder="https://chat.example.com"
							name="<?php echo esc_attr( SITE_CHAT_OPTION ); ?>[server]" value="<?php echo esc_attr( $s['server'] ); ?>">
						<p class="description">The API key stays on this server and is never stored in WordPress.</p>
					</td>
				</tr>
				<tr>
					<th><label for="sc-title">Window title</label></th>
					<td><input id="sc-title" class="regular-text" type="text"
						name="<?php echo esc_attr( SITE_CHAT_OPTION ); ?>[title]" value="<?php echo esc_attr( $s['title'] ); ?>"></td>
				</tr>
				<tr>
					<th><label for="sc-color">Colour</label></th>
					<td><input id="sc-color" type="color"
						name="<?php echo esc_attr( SITE_CHAT_OPTION ); ?>[color]" value="<?php echo esc_attr( $s['color'] ); ?>"></td>
				</tr>
				<tr>
					<th><label for="sc-lang">Language</label></th>
					<td><select id="sc-lang" name="<?php echo esc_attr( SITE_CHAT_OPTION ); ?>[lang]">
						<option value="fa" <?php selected( $s['lang'], 'fa' ); ?>>فارسی</option>
						<option value="en" <?php selected( $s['lang'], 'en' ); ?>>English</option>
					</select></td>
				</tr>
			</table>
			<?php submit_button(); ?>
		</form>
	</div>
	<?php
}

add_action( 'wp_footer', function () {
	$s = site_chat_settings();
	if ( '' === $s['server'] ) {
		return;
	}
	printf(
		'<script src="%s" data-title="%s" data-color="%s" data-lang="%s" defer></script>',
		esc_url( $s['server'] . '/widget.js' ),
		esc_attr( $s['title'] ),
		esc_attr( $s['color'] ),
		esc_attr( $s['lang'] )
	);
} );
