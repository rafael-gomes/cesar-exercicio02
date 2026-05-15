import os

def gerar_relatorio_usuario(nome_usuario, nome_arquivo):
    base_dir = f"/var/relatorios/{nome_usuario}"
    os.makedirs(base_dir, exist_ok=True)
    
    # Resolver caminho completo e validar contra path traversal
    caminho_completo = os.path.abspath(os.path.join(base_dir, nome_arquivo))
    base_dir_abs = os.path.abspath(base_dir)
    
    if not caminho_completo.startswith(base_dir_abs):
        raise ValueError("Tentativa de path traversal detectada!")
    
    print(f"Caminho do arquivo gerado: {caminho_completo}")
    
    with open(caminho_completo, 'w') as f:
        f.write("Conteúdo do relatório secreto.")

gerar_relatorio_usuario("admin", "../../../../etc/passwd")
