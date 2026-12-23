# `title: blank` in _config.yml tells al-folio to show the owner's name, but
# jekyll-feed takes it literally and publishes a feed titled "blank".
Jekyll::Hooks.register :pages, :post_render do |page|
  next unless page.url == '/feed.xml' && page.site.config['title'] == 'blank'

  name = page.site.config.values_at('first_name', 'last_name').join(' ')
  page.output = page.output.sub('<title type="html">blank</title>', %(<title type="html">#{name}</title>))
end
