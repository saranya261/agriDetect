import os
import re

html_files = ['dashboard.html', 'settings.html', 'Market.html', 'history.html', 'weather.html', 'home.html', 'login.html']

css_inject = """
    :root[data-theme="dark"] {
      --primary: #10b981;
      --primary-dark: #34d399;
      --primary-light: #064e3b;
      --bg-color: #0f172a;
      --surface: #1e293b;
      --text-main: #f8fafc;
      --text-muted: #94a3b8;
      --border-color: #334155;
    }
"""

js_inject = """
  let patchedSidebarOpen = false;
  
  if (typeof toggleSidebar === 'undefined') {
    window.toggleSidebar = function() { patchedSidebarOpen ? closeSidebar() : openSidebar(); }
  }

  if (typeof openSidebar === 'undefined') {
    window.openSidebar = function() {
      patchedSidebarOpen = true;
      const sidebar = document.getElementById('sidebar') || document.querySelector('.sidebar');
      const toggle = document.getElementById('sidebar-toggle');
      const overlay = document.getElementById('sidebar-overlay');
      const mainContent = document.getElementById('main-content') || document.querySelector('.main-content');
      
      if(sidebar) sidebar.classList.remove('closed');
      if(toggle) toggle.style.display = 'none';
      if(overlay) overlay.style.display = 'none';
      if(mainContent) mainContent.classList.remove('expanded');
      // If we have inline styles to adjust
      if(mainContent && getComputedStyle(mainContent).marginLeft === '0px') {
        mainContent.style.marginLeft = '280px';
      }
    }
  }

  if (typeof closeSidebar === 'undefined') {
    window.closeSidebar = function() {
      patchedSidebarOpen = false;
      const sidebar = document.getElementById('sidebar') || document.querySelector('.sidebar');
      const toggle = document.getElementById('sidebar-toggle');
      const overlay = document.getElementById('sidebar-overlay');
      const mainContent = document.getElementById('main-content') || document.querySelector('.main-content');
      
      if(sidebar) sidebar.classList.add('closed');
      if(toggle) toggle.style.display = 'flex';
      if(overlay) overlay.style.display = 'block';
      if(mainContent) mainContent.classList.add('expanded');
      if(mainContent) mainContent.style.marginLeft = '0';
    }
  }

  if (typeof loadTheme === 'undefined') {
    window.loadTheme = function() {
      const t = localStorage.getItem('agri_theme') || 'light';
      document.documentElement.setAttribute('data-theme', t);
    }
  }

  if (typeof loadFont === 'undefined') {
    window.loadFont = function() {
      const f = localStorage.getItem('agri_font') || 'medium';
      const map = { small: '14px', medium: '16px', large: '18px' };
      document.documentElement.style.fontSize = map[f];
    }
  }

  if (typeof loadTheme === 'function') loadTheme();
  if (typeof loadFont === 'function') loadFont();
"""

for fname in html_files:
    path = os.path.join('templates', fname)
    if not os.path.exists(path): continue
    
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()
        
    # Inject CSS after :root { ... }
    if ':root[data-theme="dark"]' not in content:
        content = re.sub(r'(:root\s*\{[^}]+\})', r'\1\n' + css_inject, content, count=1)
        
    # Only inject JS if it's missing loadFont
    if 'function loadFont' not in content and 'function() { patchedSidebarOpen' not in content:
        # inject before closing body
        content = content.replace('</body>', '<script>\n' + js_inject + '\n</script>\n</body>')
            
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)

print("Patch applied to all templates successfully.")
