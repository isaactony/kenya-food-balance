select dataset, file, url, bytes::bigint as bytes, sha256 from {{ source('raw', 'fao_documents') }}
