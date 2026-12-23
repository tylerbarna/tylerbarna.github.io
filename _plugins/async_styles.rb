# Loads stylesheets from other sites (icons and web fonts) in the background, so
# the browser can draw the page without waiting for them.
#
# The theme puts `defer` on these links, but that only works on scripts. A "print"
# stylesheet doesn't block drawing; once loaded, it's switched on for all media.
# The <noscript> copy covers visitors without JavaScript.
#
# The main text font is hosted here and preloaded, so text doesn't change font and
# re-wrap after it's drawn. Its @font-face is in assets/css/main.scss.
module AsyncStyles
  LINK = /<link\b[^>]*>/m
  HINTS = <<~HTML
    <link rel="preload" href="/assets/fonts/roboto-latin.woff2" as="font" type="font/woff2" crossorigin>
    <link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>
  HTML

  def self.rewrite(html)
    changed = false
    html = html.gsub(LINK) do |tag|
      next tag unless tag.match?(/rel="stylesheet"/) && tag.match?(%r{href="https://}) && !tag.include?('media=')

      changed = true
      plain = tag.sub(/\sdefer\b/, '')
      %(#{plain.sub('<link', %(<link media="print" onload="this.onload=null;this.media='all'"))}<noscript>#{plain}</noscript>)
    end
    changed ? html.sub(/<title>/) { "#{HINTS}<title>" } : html
  end
end

Jekyll::Hooks.register [:pages, :documents], :post_render do |doc|
  doc.output = AsyncStyles.rewrite(doc.output) if doc.output_ext == '.html' && doc.output
end
