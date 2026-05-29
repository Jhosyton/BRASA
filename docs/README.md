# BRASA - Buscador de Limites IBGE

**BRASA** é um plugin brasileiro para QGIS desenvolvido para facilitar o download de limites territoriais oficiais do IBGE diretamente dentro do ambiente GIS.

## Desenvolvedor

**Jhosyton Correia Chaves**  
Biólogo e analista de Geoprocessamento
Nova Iguaçu - RJ, Brasil

## Objetivo

O objetivo do BRASA é simplificar o acesso a dados territoriais oficiais do Brasil, reduzindo etapas manuais de busca, download, reprojeção e carregamento de arquivos vetoriais no QGIS.

## Recursos atuais

- Download de municípios
- Download de estados
- Download de grandes regiões
- Download de regiões geográficas imediatas
- Download de regiões geográficas intermediárias
- Pesquisa por nome
- Seleção múltipla
- Exportação em GeoPackage, Shapefile e KML
- Reprojeção automática
- Adição automática ao projeto QGIS

## Fontes dos dados

Os limites são obtidos a partir dos serviços públicos de dados geográficos do IBGE.

## Sistema de referência

O BRASA mantém o sistema de referência original fornecido pelo serviço de malhas do IBGE.

A reprojeção deve ser feita posteriormente pelo usuário no QGIS, conforme a área de estudo e a finalidade do projeto.

## Limitações atuais

- Distritos foram removidos temporariamente por instabilidade na obtenção da malha vetorial.
- Bairros e setores censitários ainda não estão disponíveis nesta versão.
- O plugin depende de conexão com a internet.

## Futuras versões

### BRASA 2.1

- Suporte a bairros, quando disponível
- Suporte a setores censitários
- Seleção por clique no mapa
- Download agrupado em camada única
- Escolha automática do fuso UTM por UF
- Melhorias visuais na interface

### BRASA 3.0

- Integração com outras bases públicas
- Camadas ambientais
- Hidrografia
- Unidades de conservação
- Terras indígenas
- MapBiomas

## Licença

A definir.

## Repositório

https://github.com/Jhosyton/BRASA
