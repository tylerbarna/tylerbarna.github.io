# Keeps retired URLs working. A page that lists old paths under `redirect_from`
# in its front matter gets a stub at each one that forwards to it.
#
# GitHub Pages can't send a 301, but Google treats a zero-second meta refresh as a
# permanent redirect. (The theme's own `redirect:` waits 3 seconds, which counts
# as temporary, so the old URL would stay in the index.)
module RedirectFrom
  class Generator < Jekyll::Generator
    safe true
    priority :lowest

    def generate(site)
      site.pages.dup.each do |target|
        Array(target.data['redirect_from']).each do |old_path|
          site.pages << stub(site, old_path, site.config['url'].to_s + site.config['baseurl'].to_s + target.url)
        end
      end
    end

    private

    def stub(site, old_path, url)
      page = Jekyll::PageWithoutAFile.new(site, site.source, old_path, 'index.html')
      page.data.merge!('layout' => nil, 'sitemap' => false)
      page.content = <<~HTML
        <!DOCTYPE html>
        <html lang="en">
          <head>
            <meta charset="utf-8">
            <title>Redirecting</title>
            <meta http-equiv="refresh" content="0; url=#{url}">
            <link rel="canonical" href="#{url}">
          </head>
          <body><p>This page has moved to <a href="#{url}">#{url}</a>.</p></body>
        </html>
      HTML
      page
    end
  end
end
