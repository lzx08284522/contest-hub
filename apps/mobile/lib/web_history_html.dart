import 'dart:html' as html;

void replaceWebUrl(String url) => html.window.history.replaceState(null, '', url);
