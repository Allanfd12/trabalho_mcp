# Architecture Decision Records — Melhores Marcas

---

## ADR-01: Arquitetura Orientada a Serviços (SOA)

**Contexto:**
Manter front-end móvel simples e dados persistidos em solução de nuvem robusta baseada em serviços web.

**Decisão:**
Adotar Arquitetura Orientada a Serviços com back-end centralizador de lógica de negócio e persistência.

**Status:** Proposto

**Consequências:**
- Centralização de dados
- Facilidade de manutenção
- Dependência de rede

---

## ADR-02: Uso de Lazy Loading

**Contexto:**
Necessidade de eficiência em dispositivos móveis.

**Decisão:**
Carregamento incremental de dados através de mecanismo de paginação de dados.

**Status:** Proposto

**Consequências:**
- Melhor desempenho
- Maior complexidade

---

## ADR-03: Suporte a Usuários Autenticados e Não Autenticados

**Contexto:**
Necessidade de acesso amplo ao sistema com restrições específicas.

**Decisão:**
Permitir uso com e sem autenticação.

**Status:** Proposto

**Consequências:**
- Maior acessibilidade
- Necessidade de controle de permissões

---

## ADR-04: Autenticação via Contas do Dispositivo

**Contexto:**
Login baseado em contas já cadastradas no dispositivo.

**Decisão:**
Utilizar autenticação integrada ao sistema operacional.

**Status:** Proposto

**Consequências:**
- Simplificação do login
- Dependência de serviços externos

---

## ADR-05: Desenvolvimento Multiplataforma

**Contexto:**
Necessidade de suporte a múltiplos sistemas operacionais.

**Decisão:**
Desenvolver utilizando ecossistema híbrido, tal como, por exemplo, [Flutter](https://flutter.dev/).

**Status:** Proposto

**Consequências:**
- Disponibilização através de diferentes marketplaces
- Possíveis limitações de desempenho

---

## ADR-06: Ordenação Inicial Simples de Produtos

**Contexto:**
Ausência de critérios sofisticados de ordenação.

**Decisão:**
Ordenação por data de publicação do feed de produto.

**Status:** Proposto

**Consequências:**
- Simplicidade
- Baixa relevância para o usuário

---

## ADR-07: Engajamento de Usuários

**Contexto:**
Disponibilizar ferramentas de interação e opinião pode gerar engajamento.

**Decisão:**
Implementar mecanismo de compartilhamento de informações sobre produtos, além de curtidas e registro de opiniões.

**Status:** Proposto

**Consequências:**
- Socialização através do aplicativo
- Necessidade de moderação
