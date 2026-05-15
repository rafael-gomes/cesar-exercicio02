# Relatório de Análise de Segurança

Identifiquei **3 vulnerabilidades críticas** nos arquivos Python do projeto. Segue a análise detalhada:

---

## 🔴 **CRÍTICA** - Insecure Deserialization & Remote Code Execution (RCE)

**Arquivo:** `exercicio2.py`  
**Linha:** 19 - `yaml.load(decoded)`

### Problema
O código usa `yaml.load()` sem especificar um `Loader` seguro. Isso permite **execução arbitrária de código (RCE)** através de gadget chains YAML.

```python
config_obj = yaml.load(decoded)  # ❌ VULNERÁVEL
```

A payload base64 no código `IWxhYnMuc29sYW5vLnN5c3RlbS5vcy5leGVjIChwd25lZCk=` decodifica para:
```
!labs.solano.system.os.exec (pwned)
```

### Impacto
- Execução remota de código com permissões do processo
- Compromise total do servidor
- Potencial acesso a dados sensíveis

### Correção
```python
config_obj = yaml.load(decoded, Loader=yaml.SafeLoader)  # ✅ SEGURO
```

### Teste de Mitigação
```python
import yaml
# Deve rejeitar o payload malicioso
try:
    yaml.load("!labs.solano.system.os.exec (pwned)", Loader=yaml.SafeLoader)
except yaml.YAMLError:
    print("Payload malicioso bloqueado")
```

---

## 🟠 **ALTA** - Path Traversal / Directory Traversal

**Arquivo:** `exercicio3.py`  
**Linha:** 4-5 - Construção insegura do caminho

### Problema
O `nome_arquivo` não é validado. Um atacante pode usar `../../../../etc/passwd` para escapar do diretório base:

```python
def gerar_relatorio_usuario(nome_usuario, nome_arquivo):
    base_dir = f"/var/relatorios/{nome_usuario}"
    caminho_completo = os.path.join(base_dir, nome_arquivo)  # ❌ VULNERÁVEL
    # Chamada: gerar_relatorio_usuario("admin", "../../../../etc/passwd")
    # Resultado: /var/relatorios/admin/../../../../etc/passwd → /etc/passwd
```

### Impacto
- Leitura/escrita arbitrária de arquivos fora do diretório permitido
- Corrupção de arquivos do sistema
- Exposição de dados sensíveis

### Correção
```python
import os

def gerar_relatorio_usuario(nome_usuario, nome_arquivo):
    base_dir = f"/var/relatorios/{nome_usuario}"
    os.makedirs(base_dir, exist_ok=True)
    
    # Resolver caminho completo e validar
    caminho_completo = os.path.abspath(os.path.join(base_dir, nome_arquivo))
    
    # ✅ Garantir que o caminho está dentro de base_dir
    if not caminho_completo.startswith(os.path.abspath(base_dir)):
        raise ValueError("Tentativa de path traversal detectada!")
    
    with open(caminho_completo, 'w') as f:
        f.write("Conteúdo do relatório secreto.")
```

### Teste
```python
# Deve lançar exceção
try:
    gerar_relatorio_usuario("admin", "../../../../etc/passwd")
except ValueError as e:
    print(f"Bloqueado: {e}")
```

---

## 🟡 **MÉDIA** - Race Condition / Condição de Corrida

**Arquivo:** `example1.py`  
**Linha:** 12-16 - Acesso não sincronizado a recurso compartilhado

### Problema
O `mutex` é criado mas **nunca utilizado**. A verificação e modificação do estoque não são atômicas:

```python
def comprar_item(self, usuario):
    if self.estoque['item_raro'] > 0:      # ❌ SEM LOCK
        time.sleep(0.5)
        self.estoque['item_raro'] -= 1     # ❌ SEM LOCK
```

**Cenário de exploração:**
1. Alice checa: `estoque = 1 > 0` ✓
2. Bob checa: `estoque = 1 > 0` ✓
3. Alice decrementa: `estoque = 0`
4. Bob decrementa: `estoque = -1` ← **INVÁLIDO!**

### Impacto
- Venda de itens não disponíveis (overselling)
- Inconsistência de dados
- Prejuízo financeiro

### Correção
```python
def comprar_item(self, usuario):
    with self.mutex:  # ✅ LOCK OBRIGATÓRIO
        print(f"{usuario} quer comprar o item_raro.")
        if self.estoque['item_raro'] > 0:
            time.sleep(0.5)
            self.estoque['item_raro'] -= 1
            print(f"{usuario} comprou com sucesso! Estoque restante: {self.estoque['item_raro']}")
            return True
        else:
            print(f"{usuario}: Estoque esgotado!")
            return False
```

### Teste de Regressão
```python
import threading

def test_concurrent_purchases():
    loja = LojaOnline()
    threads = []
    compras_sucesso = []
    
    def comprar():
        result = loja.comprar_item(threading.current_thread().name)
        compras_sucesso.append(result)
    
    # 5 tentativas com 1 item disponível
    for i in range(5):
        t = threading.Thread(target=comprar)
        threads.append(t)
        t.start()
    
    for t in threads:
        t.join()
    
    # Deve haver exatamente 1 compra bem-sucedida
    assert compras_sucesso.count(True) == 1, "Race condition detectada!"
```

---

## 📋 Resumo de Severidade

| Arquivo | Vulnerabilidade | Severidade | OWASP |
|---------|-----------------|-----------|-------|
| exercicio2.py | Insecure Deserialization (RCE) | **CRÍTICA** | A8:2021 |
| exercicio3.py | Path Traversal | **ALTA** | A01:2021 |
| example1.py | Race Condition | **MÉDIA** | A04:2021 |

---

## ✅ Próximos Passos Recomendados

1. **Imediato (Exercício 2):** Substituir `yaml.load()` por `yaml.safe_load()`
2. **Urgente (Exercício 3):** Implementar validação de caminho com `os.path.abspath()`
3. **Alta Prioridade (Exercício 1):** Envolver acesso ao dicionário com `with self.mutex`
4. Adicionar testes unitários para regressão em CI/CD
