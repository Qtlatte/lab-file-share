import os
from flask import Flask, request, render_template_string, send_from_directory, jsonify
from datetime import datetime

app = Flask(__name__)

UPLOAD_FOLDER = r'D:\PythonProjects\资源拉取\src'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config['MAX_CONTENT_LENGTH'] = 20 * 1024 * 1024 * 1024  # 20GB

def format_size(size):
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size < 1024.0:
            return f"{size:.2f} {unit}"
        size /= 1024.0

def format_time(timestamp):
    dt = datetime.fromtimestamp(timestamp)
    return dt.strftime('%Y-%m-%d %H:%M:%S')

HTML_TEMPLATE = '''
<!doctype html>
<html lang="zh-cn">
<head>
  <meta charset="UTF-8">
  <title>📂 文件上传</title>
  <style>
    body {
      font-family: Roboto, system-ui, sans-serif;
      background: #fafafa;
      padding: 40px;
      color: #333;
    }
    .container {
      max-width: 800px;
      margin: auto;
    }
    h1, h3 {
      color: #333;
    }
    .card {
      background: #fff;
      border-radius: 8px;
      box-shadow: 0 2px 8px rgba(0,0,0,0.1);
      margin-bottom: 1.5rem;
      padding: 1rem 1.5rem;
    }
    #drop-area {
      border: 2px dashed #3f51b5;
      border-radius: 8px;
      padding: 40px;
      text-align: center;
      color: #3f51b5;
      background: #f0f0f0;
      transition: background 0.3s;
      cursor: pointer;
      margin-bottom: 1rem;
    }
    #drop-area.hover {
      background: #e8eaf6;
    }
    .btn {
      display: inline-block;
      background: #3f51b5;
      color: #fff;
      border: none;
      border-radius: 4px;
      padding: 0.5rem 1rem;
      text-decoration: none;
      cursor: pointer;
      transition: box-shadow 0.2s, background 0.2s;
    }
    .btn:hover {
      background: #303f9f;
      box-shadow: 0 2px 4px rgba(0,0,0,0.3);
    }
    .btn-outline {
      background: none;
      color: #f44336;
      border: 1px solid #f44336;
    }
    .btn-outline:hover {
      background: #f44336;
      color: #fff;
    }
    .progress {
      height: 4px;
      background: #e0e0e0;
      border-radius: 2px;
      overflow: hidden;
      margin-top: 1rem;
    }
    .progress-bar {
      height: 100%;
      background: #3f51b5;
      width: 0%;
      transition: width 0.4s ease;
    }
    .file-list {
      list-style: none;
      padding: 0;
    }
    .file-item {
      background: #fff;
      border-radius: 8px;
      box-shadow: 0 1px 4px rgba(0,0,0,0.1);
      padding: 1rem;
      margin-bottom: 1rem;
    }
    .file-info {
      display: flex;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 0.5rem;
    }
    .file-meta {
      display: flex;
      gap: 1rem;
      flex-wrap: wrap;
      font-size: 0.9rem;
      color: #666;
    }
    code {
      background: #e0e0e0;
      padding: 0.2rem 0.4rem;
      border-radius: 4px;
      display: inline-block;
      margin-top: 0.3rem;
    }
    .btn-group {
      display: flex;
      gap: 0.5rem;
    }
    .text-muted {
      color: #888;
      font-size: 0.85rem;
    }
  </style>
</head>
<body>
    <div class="container">
     <h1>全新的文件系统：http://172.21.1.236</h1>
        <a href="http://172.21.1.236" class="file-link" target="_blank" rel="noopener noreferrer">
                访问文件系统
        </a>
     </div>
  <div class="container">
    <h1>📂 文件上传</h1>

    <div id="drop-area">
      <p>拖放文件到这里上传<br>或点击选择文件上传</p>
    </div>

    <div class="card">
      <form id="upload-form">
        <input type="file" id="file-input" required>
        <button type="submit" class="btn">上传</button>
        <div class="progress">
          <div id="progress-bar" class="progress-bar"></div>
        </div>
        <div id="speed" class="text-muted">网速：0 MB/s</div>
      </form>
    </div>

    <h3>📄 已上传文件</h3>
    {% if files %}
    <ul class="file-list">
      {% for file in files %}
      <li class="file-item">
        <div class="file-info">
          <div>
            <strong>{{ file.name }}</strong>
            <div class="file-meta">
              <span>{{ file.size }}</span>
              <span>{{ file.time }}</span>
            </div>
          </div>
          <div class="btn-group">
            <a href="{{ url_for('download_file', filename=file.name) }}" class="btn">⬇️ 下载</a>
            <button onclick="deleteFile('{{ file.name }}')" class="btn btn-outline">🗑️ 删除</button>
          </div>
        </div>
        <div>
          <span class="text-muted">wget：</span>
          <code>wget http://{{ host }}/pull/{{ file.name }}</code>
        </div>
      </li>
      {% endfor %}
    </ul>
    {% else %}
    <p class="text-muted">暂无文件。</p>
    {% endif %}
  </div>

  <script>
    const form = document.getElementById('upload-form');
    const fileInput = document.getElementById('file-input');
    const progressBar = document.getElementById('progress-bar');
    const speedDisplay = document.getElementById('speed');
    const dropArea = document.getElementById('drop-area');

    form.addEventListener('submit', function(e) {
      e.preventDefault();
      const file = fileInput.files[0];
      if (file) uploadFile(file);
    });

    ['dragenter', 'dragover'].forEach(eventName => {
      dropArea.addEventListener(eventName, (e) => {
        e.preventDefault();
        dropArea.classList.add('hover');
      }, false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
      dropArea.addEventListener(eventName, (e) => {
        e.preventDefault();
        dropArea.classList.remove('hover');
      }, false);
    });

    dropArea.addEventListener('drop', (e) => {
      const dt = e.dataTransfer;
      const files = dt.files;
      if (files.length > 0) {
        uploadFile(files[0]);
      }
    });

    dropArea.addEventListener('click', () => {
      fileInput.click();
    });

    function uploadFile(file) {
      const xhr = new XMLHttpRequest();
      const formData = new FormData();
      formData.append('file', file);

      let lastLoaded = 0;
      let lastTime = Date.now();

      xhr.upload.addEventListener('progress', function(e) {
        if (e.lengthComputable) {
          const percentComplete = (e.loaded / e.total) * 100;
          progressBar.style.width = percentComplete.toFixed(2) + '%';

          const now = Date.now();
          const timeDiff = (now - lastTime) / 1000;
          const bytesDiff = e.loaded - lastLoaded;
          if (timeDiff > 0) {
            const speedMB = (bytesDiff / (1024 * 1024)) / timeDiff;
            speedDisplay.textContent = '网速：' + speedMB.toFixed(2) + ' MB/s';
          }
          lastLoaded = e.loaded;
          lastTime = now;
        }
      });

      xhr.onload = function() {
        if (xhr.status === 200) {
          const response = JSON.parse(xhr.responseText);
          if (response.success) {
            window.location.reload();
          } else {
            alert('上传失败：' + response.message);
          }
        } else {
          alert('上传失败，状态码：' + xhr.status);
        }
      };

      xhr.onerror = function() {
        alert('上传出错，请检查网络！');
      };

      xhr.open('POST', '/', true);
      xhr.send(formData);
    }

    function deleteFile(filename) {
      if (!confirm('确定要删除此文件吗？')) return;

      fetch('/delete/' + encodeURIComponent(filename), {
        method: 'DELETE'
      })
      .then(response => response.json())
      .then(data => {
        if (data.success) {
          window.location.reload();
        } else {
          alert('删除失败：' + data.message);
        }
      })
      .catch(err => {
        alert('删除失败：' + err);
      });
    }
  </script>
</body>
</html>
'''

@app.route('/', methods=['GET', 'POST'])
def upload_file():
    if request.method == 'POST':
        try:
            uploaded_file = request.files.get('file')
            if not uploaded_file:
                return jsonify({'success': False, 'message': '未找到文件'}), 400

            filename = uploaded_file.filename
            if not filename:
                return jsonify({'success': False, 'message': '文件名为空'}), 400

            save_path = os.path.join(UPLOAD_FOLDER, filename)

            with open(save_path, 'wb') as f:
                while True:
                    chunk = uploaded_file.stream.read(8192)
                    if not chunk:
                        break
                    f.write(chunk)

            return jsonify({'success': True, 'message': '上传成功'})
        except Exception as e:
            print(f"上传异常: {e}")
            return jsonify({'success': False, 'message': f'上传失败：{str(e)}'}), 500

    file_list = []
    for fname in sorted(os.listdir(UPLOAD_FOLDER)):
        fpath = os.path.join(UPLOAD_FOLDER, fname)
        if os.path.isfile(fpath):
            fsize = os.path.getsize(fpath)
            fmt_time = format_time(os.path.getmtime(fpath))
            file_list.append({'name': fname, 'size': format_size(fsize), 'time': fmt_time})

    return render_template_string(
        HTML_TEMPLATE,
        files=file_list,
        host=request.host
    )

@app.route('/pull/<filename>')
def download_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename, as_attachment=True)

@app.route('/delete/<filename>', methods=['DELETE'])
def delete_file(filename):
    try:
        file_path = os.path.join(UPLOAD_FOLDER, filename)
        if os.path.exists(file_path):
            os.remove(file_path)
            return jsonify({'success': True, 'message': '文件已删除'})
        else:
            return jsonify({'success': False, 'message': '文件不存在'}), 404
    except Exception as e:
        return jsonify({'success': False, 'message': f'删除失败：{str(e)}'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
