/* Forces libssl/libcrypto into a binary (systemd-resolved) and tells the weakly-bound loaders that they are present. */
extern void ASN1_ANY_it();
extern void ASN1_BIT_STRING_it();
extern void ASN1_BMPSTRING_it();
extern void ASN1_BMPSTRING_new();
extern void ASN1_IA5STRING_it();
extern void ASN1_INTEGER_dup();
extern void ASN1_INTEGER_free();
extern void ASN1_INTEGER_set();
extern void ASN1_OBJECT_it();
extern void ASN1_OCTET_STRING_free();
extern void ASN1_OCTET_STRING_it();
extern void ASN1_OCTET_STRING_set();
extern void ASN1_STRING_get0_data();
extern void ASN1_STRING_length();
extern void ASN1_STRING_new();
extern void ASN1_STRING_set();
extern void ASN1_STRING_set0();
extern void ASN1_TIME_free();
extern void ASN1_TIME_set();
extern void ASN1_TYPE_new();
extern void ASN1_get_object();
extern void ASN1_item_d2i();
extern void ASN1_item_free();
extern void ASN1_item_i2d();
extern void ASN1_item_new();
extern void BIO_ctrl();
extern void BIO_find_type();
extern void BIO_free();
extern void BIO_free_all();
extern void BIO_new();
extern void BIO_new_mem_buf();
extern void BIO_new_socket();
extern void BIO_s_mem();
extern void BIO_write();
extern void BN_CTX_free();
extern void BN_CTX_new();
extern void BN_CTX_secure_new();
extern void BN_add();
extern void BN_add_word();
extern void BN_bin2bn();
extern void BN_bn2bin();
extern void BN_bn2binpad();
extern void BN_bn2nativepad();
extern void BN_check_prime();
extern void BN_clear_free();
extern void BN_cmp();
extern void BN_copy();
extern void BN_free();
extern void BN_is_negative();
extern void BN_mod_exp();
extern void BN_mod_inverse();
extern void BN_mod_lshift1_quick();
extern void BN_mod_mul();
extern void BN_mod_sqr();
extern void BN_mod_sub();
extern void BN_mul();
extern void BN_new();
extern void BN_nnmod();
extern void BN_num_bits();
extern void BN_secure_new();
extern void BN_set_word();
extern void BN_sub_word();
extern void CRYPTO_free();
extern void ECDSA_SIG_free();
extern void ECDSA_SIG_get0_r();
extern void ECDSA_SIG_get0_s();
extern void ECDSA_SIG_new();
extern void ECDSA_SIG_set0();
extern void EC_GROUP_free();
extern void EC_GROUP_get0_generator();
extern void EC_GROUP_get0_order();
extern void EC_GROUP_get_curve();
extern void EC_GROUP_get_curve_name();
extern void EC_GROUP_get_degree();
extern void EC_GROUP_get_field_type();
extern void EC_GROUP_new_by_curve_name();
extern void EC_POINT_free();
extern void EC_POINT_new();
extern void EC_POINT_oct2point();
extern void EC_POINT_point2buf();
extern void EC_POINT_point2oct();
extern void EC_POINT_set_affine_coordinates();
extern void ERR_clear_error();
extern void ERR_error_string();
extern void ERR_error_string_n();
extern void ERR_get_error();
extern void ERR_peek_last_error();
extern void EVP_CIPHER_CTX_ctrl();
extern void EVP_CIPHER_CTX_free();
extern void EVP_CIPHER_CTX_get_block_size();
extern void EVP_CIPHER_CTX_get_tag_length();
extern void EVP_CIPHER_CTX_new();
extern void EVP_CIPHER_fetch();
extern void EVP_CIPHER_free();
extern void EVP_CIPHER_get_block_size();
extern void EVP_CIPHER_get_iv_length();
extern void EVP_CIPHER_get_key_length();
extern void EVP_DecryptFinal_ex();
extern void EVP_DecryptInit_ex();
extern void EVP_DecryptUpdate();
extern void EVP_Digest();
extern void EVP_DigestFinal_ex();
extern void EVP_DigestInit_ex();
extern void EVP_DigestSign();
extern void EVP_DigestSignInit();
extern void EVP_DigestUpdate();
extern void EVP_DigestVerify();
extern void EVP_DigestVerifyInit();
extern void EVP_EncryptFinal_ex();
extern void EVP_EncryptInit();
extern void EVP_EncryptInit_ex();
extern void EVP_EncryptUpdate();
extern void EVP_KDF_CTX_free();
extern void EVP_KDF_CTX_new();
extern void EVP_KDF_derive();
extern void EVP_KDF_fetch();
extern void EVP_KDF_free();
extern void EVP_MAC_CTX_free();
extern void EVP_MAC_CTX_get_mac_size();
extern void EVP_MAC_CTX_new();
extern void EVP_MAC_fetch();
extern void EVP_MAC_final();
extern void EVP_MAC_free();
extern void EVP_MAC_init();
extern void EVP_MAC_update();
extern void EVP_MD_CTX_copy_ex();
extern void EVP_MD_CTX_free();
extern void EVP_MD_CTX_get0_md();
extern void EVP_MD_CTX_new();
extern void EVP_MD_CTX_set_pkey_ctx();
extern void EVP_MD_fetch();
extern void EVP_MD_free();
extern void EVP_MD_get0_name();
extern void EVP_MD_get_size();
extern void EVP_MD_get_type();
extern void EVP_PKEY_CTX_free();
extern void EVP_PKEY_CTX_new();
extern void EVP_PKEY_CTX_new_from_name();
extern void EVP_PKEY_CTX_new_id();
extern void EVP_PKEY_CTX_set0_rsa_oaep_label();
extern void EVP_PKEY_CTX_set_ec_paramgen_curve_nid();
extern void EVP_PKEY_CTX_set_rsa_keygen_bits();
extern void EVP_PKEY_CTX_set_rsa_oaep_md();
extern void EVP_PKEY_CTX_set_rsa_padding();
extern void EVP_PKEY_CTX_set_signature_md();
extern void EVP_PKEY_derive();
extern void EVP_PKEY_derive_init();
extern void EVP_PKEY_derive_set_peer();
extern void EVP_PKEY_encrypt();
extern void EVP_PKEY_encrypt_init();
extern void EVP_PKEY_eq();
extern void EVP_PKEY_free();
extern void EVP_PKEY_fromdata();
extern void EVP_PKEY_fromdata_init();
extern void EVP_PKEY_generate();
extern void EVP_PKEY_get1_encoded_public_key();
extern void EVP_PKEY_get_base_id();
extern void EVP_PKEY_get_bits();
extern void EVP_PKEY_get_bn_param();
extern void EVP_PKEY_get_group_name();
extern void EVP_PKEY_get_id();
extern void EVP_PKEY_get_octet_string_param();
extern void EVP_PKEY_get_size();
extern void EVP_PKEY_get_utf8_string_param();
extern void EVP_PKEY_keygen();
extern void EVP_PKEY_keygen_init();
extern void EVP_PKEY_new();
extern void EVP_PKEY_new_raw_public_key();
extern void EVP_PKEY_public_check();
extern void EVP_PKEY_sign();
extern void EVP_PKEY_sign_init();
extern void EVP_PKEY_verify();
extern void EVP_PKEY_verify_init();
extern void EVP_aes_256_ctr();
extern void EVP_aes_256_gcm();
extern void EVP_get_cipherbyname();
extern void EVP_get_digestbyname();
extern void EVP_sha1();
extern void EVP_sha256();
extern void EVP_sha384();
extern void EVP_sha512();
extern void HMAC();
extern void OBJ_nid2obj();
extern void OBJ_nid2sn();
extern void OBJ_sn2nid();
extern void OBJ_txt2obj();
extern void OPENSSL_sk_new_null();
extern void OPENSSL_sk_num();
extern void OPENSSL_sk_pop_free();
extern void OPENSSL_sk_push();
extern void OPENSSL_sk_value();
extern void OSSL_EC_curve_nid2name();
extern void OSSL_PARAM_BLD_free();
extern void OSSL_PARAM_BLD_new();
extern void OSSL_PARAM_BLD_push_BN();
extern void OSSL_PARAM_BLD_push_octet_string();
extern void OSSL_PARAM_BLD_push_uint();
extern void OSSL_PARAM_BLD_push_utf8_string();
extern void OSSL_PARAM_BLD_to_param();
extern void OSSL_PARAM_construct_BN();
extern void OSSL_PARAM_construct_end();
extern void OSSL_PARAM_construct_octet_string();
extern void OSSL_PARAM_construct_utf8_string();
extern void OSSL_PARAM_free();
extern void OSSL_PROVIDER_try_load();
extern void OSSL_STORE_INFO_free();
extern void OSSL_STORE_INFO_get1_CERT();
extern void OSSL_STORE_INFO_get1_PKEY();
extern void OSSL_STORE_close();
extern void OSSL_STORE_expect();
extern void OSSL_STORE_load();
extern void OSSL_STORE_open();
extern void PEM_read_PUBKEY();
extern void PEM_read_PrivateKey();
extern void PEM_read_X509();
extern void PEM_read_bio_PrivateKey();
extern void PEM_read_bio_X509();
extern void PEM_write();
extern void PEM_write_PUBKEY();
extern void PEM_write_PrivateKey();
extern void PEM_write_X509();
extern void PKCS5_PBKDF2_HMAC();
extern void PKCS7_ATTR_SIGN_it();
extern void PKCS7_SIGNER_INFO_free();
extern void PKCS7_SIGNER_INFO_new();
extern void PKCS7_SIGNER_INFO_set();
extern void PKCS7_add0_attrib_signing_time();
extern void PKCS7_add1_attrib_digest();
extern void PKCS7_add_attrib_content_type();
extern void PKCS7_add_attrib_smimecap();
extern void PKCS7_add_certificate();
extern void PKCS7_add_signed_attribute();
extern void PKCS7_add_signer();
extern void PKCS7_content_new();
extern void PKCS7_ctrl();
extern void PKCS7_dataFinal();
extern void PKCS7_dataInit();
extern void PKCS7_free();
extern void PKCS7_get_signer_info();
extern void PKCS7_new();
extern void PKCS7_set_content();
extern void PKCS7_set_type();
extern void PKCS7_sign();
extern void PKCS7_verify();
extern void SHA512();
extern void X509_ALGOR_free();
extern void X509_ALGOR_set0();
extern void X509_ATTRIBUTE_free();
extern void X509_NAME_free();
extern void X509_NAME_oneline();
extern void X509_NAME_set();
extern void X509_VERIFY_PARAM_set1_host();
extern void X509_VERIFY_PARAM_set1_ip();
extern void X509_VERIFY_PARAM_set_hostflags();
extern void X509_free();
extern void X509_get0_pubkey();
extern void X509_get0_serialNumber();
extern void X509_get_issuer_name();
extern void X509_get_pubkey();
extern void X509_get_signature_info();
extern void X509_get_subject_name();
extern void X509_gmtime_adj();
extern void d2i_ASN1_OCTET_STRING();
extern void d2i_ECDSA_SIG();
extern void d2i_ECPKParameters();
extern void d2i_PKCS7();
extern void d2i_PUBKEY();
extern void d2i_X509();
extern void i2d_ASN1_INTEGER();
extern void i2d_ECDSA_SIG();
extern void i2d_PKCS7();
extern void i2d_PKCS7_fp();
extern void i2d_PUBKEY();
extern void i2d_PublicKey();
extern void i2d_X509();
extern void i2d_X509_NAME();
extern void SSL_ctrl();
extern void SSL_CTX_ctrl();
extern void SSL_CTX_free();
extern void SSL_CTX_new();
extern void SSL_CTX_set_default_verify_paths();
extern void SSL_CTX_set_options();
extern void SSL_do_handshake();
extern void SSL_free();
extern void SSL_get_error();
extern void SSL_get_wbio();
extern void SSL_get0_param();
extern void SSL_get1_session();
extern void SSL_new();
extern void SSL_read();
extern void SSL_SESSION_free();
extern void SSL_set_bio();
extern void SSL_set_connect_state();
extern void SSL_set_session();
extern void SSL_set_verify();
extern void SSL_shutdown();
extern void SSL_write();
extern void TLS_client_method();
int __wasm_openssl_linked = 1;
void *const __wasm_openssl_force[] = {
        (void*)ASN1_ANY_it,
        (void*)ASN1_BIT_STRING_it,
        (void*)ASN1_BMPSTRING_it,
        (void*)ASN1_BMPSTRING_new,
        (void*)ASN1_IA5STRING_it,
        (void*)ASN1_INTEGER_dup,
        (void*)ASN1_INTEGER_free,
        (void*)ASN1_INTEGER_set,
        (void*)ASN1_OBJECT_it,
        (void*)ASN1_OCTET_STRING_free,
        (void*)ASN1_OCTET_STRING_it,
        (void*)ASN1_OCTET_STRING_set,
        (void*)ASN1_STRING_get0_data,
        (void*)ASN1_STRING_length,
        (void*)ASN1_STRING_new,
        (void*)ASN1_STRING_set,
        (void*)ASN1_STRING_set0,
        (void*)ASN1_TIME_free,
        (void*)ASN1_TIME_set,
        (void*)ASN1_TYPE_new,
        (void*)ASN1_get_object,
        (void*)ASN1_item_d2i,
        (void*)ASN1_item_free,
        (void*)ASN1_item_i2d,
        (void*)ASN1_item_new,
        (void*)BIO_ctrl,
        (void*)BIO_find_type,
        (void*)BIO_free,
        (void*)BIO_free_all,
        (void*)BIO_new,
        (void*)BIO_new_mem_buf,
        (void*)BIO_new_socket,
        (void*)BIO_s_mem,
        (void*)BIO_write,
        (void*)BN_CTX_free,
        (void*)BN_CTX_new,
        (void*)BN_CTX_secure_new,
        (void*)BN_add,
        (void*)BN_add_word,
        (void*)BN_bin2bn,
        (void*)BN_bn2bin,
        (void*)BN_bn2binpad,
        (void*)BN_bn2nativepad,
        (void*)BN_check_prime,
        (void*)BN_clear_free,
        (void*)BN_cmp,
        (void*)BN_copy,
        (void*)BN_free,
        (void*)BN_is_negative,
        (void*)BN_mod_exp,
        (void*)BN_mod_inverse,
        (void*)BN_mod_lshift1_quick,
        (void*)BN_mod_mul,
        (void*)BN_mod_sqr,
        (void*)BN_mod_sub,
        (void*)BN_mul,
        (void*)BN_new,
        (void*)BN_nnmod,
        (void*)BN_num_bits,
        (void*)BN_secure_new,
        (void*)BN_set_word,
        (void*)BN_sub_word,
        (void*)CRYPTO_free,
        (void*)ECDSA_SIG_free,
        (void*)ECDSA_SIG_get0_r,
        (void*)ECDSA_SIG_get0_s,
        (void*)ECDSA_SIG_new,
        (void*)ECDSA_SIG_set0,
        (void*)EC_GROUP_free,
        (void*)EC_GROUP_get0_generator,
        (void*)EC_GROUP_get0_order,
        (void*)EC_GROUP_get_curve,
        (void*)EC_GROUP_get_curve_name,
        (void*)EC_GROUP_get_degree,
        (void*)EC_GROUP_get_field_type,
        (void*)EC_GROUP_new_by_curve_name,
        (void*)EC_POINT_free,
        (void*)EC_POINT_new,
        (void*)EC_POINT_oct2point,
        (void*)EC_POINT_point2buf,
        (void*)EC_POINT_point2oct,
        (void*)EC_POINT_set_affine_coordinates,
        (void*)ERR_clear_error,
        (void*)ERR_error_string,
        (void*)ERR_error_string_n,
        (void*)ERR_get_error,
        (void*)ERR_peek_last_error,
        (void*)EVP_CIPHER_CTX_ctrl,
        (void*)EVP_CIPHER_CTX_free,
        (void*)EVP_CIPHER_CTX_get_block_size,
        (void*)EVP_CIPHER_CTX_get_tag_length,
        (void*)EVP_CIPHER_CTX_new,
        (void*)EVP_CIPHER_fetch,
        (void*)EVP_CIPHER_free,
        (void*)EVP_CIPHER_get_block_size,
        (void*)EVP_CIPHER_get_iv_length,
        (void*)EVP_CIPHER_get_key_length,
        (void*)EVP_DecryptFinal_ex,
        (void*)EVP_DecryptInit_ex,
        (void*)EVP_DecryptUpdate,
        (void*)EVP_Digest,
        (void*)EVP_DigestFinal_ex,
        (void*)EVP_DigestInit_ex,
        (void*)EVP_DigestSign,
        (void*)EVP_DigestSignInit,
        (void*)EVP_DigestUpdate,
        (void*)EVP_DigestVerify,
        (void*)EVP_DigestVerifyInit,
        (void*)EVP_EncryptFinal_ex,
        (void*)EVP_EncryptInit,
        (void*)EVP_EncryptInit_ex,
        (void*)EVP_EncryptUpdate,
        (void*)EVP_KDF_CTX_free,
        (void*)EVP_KDF_CTX_new,
        (void*)EVP_KDF_derive,
        (void*)EVP_KDF_fetch,
        (void*)EVP_KDF_free,
        (void*)EVP_MAC_CTX_free,
        (void*)EVP_MAC_CTX_get_mac_size,
        (void*)EVP_MAC_CTX_new,
        (void*)EVP_MAC_fetch,
        (void*)EVP_MAC_final,
        (void*)EVP_MAC_free,
        (void*)EVP_MAC_init,
        (void*)EVP_MAC_update,
        (void*)EVP_MD_CTX_copy_ex,
        (void*)EVP_MD_CTX_free,
        (void*)EVP_MD_CTX_get0_md,
        (void*)EVP_MD_CTX_new,
        (void*)EVP_MD_CTX_set_pkey_ctx,
        (void*)EVP_MD_fetch,
        (void*)EVP_MD_free,
        (void*)EVP_MD_get0_name,
        (void*)EVP_MD_get_size,
        (void*)EVP_MD_get_type,
        (void*)EVP_PKEY_CTX_free,
        (void*)EVP_PKEY_CTX_new,
        (void*)EVP_PKEY_CTX_new_from_name,
        (void*)EVP_PKEY_CTX_new_id,
        (void*)EVP_PKEY_CTX_set0_rsa_oaep_label,
        (void*)EVP_PKEY_CTX_set_ec_paramgen_curve_nid,
        (void*)EVP_PKEY_CTX_set_rsa_keygen_bits,
        (void*)EVP_PKEY_CTX_set_rsa_oaep_md,
        (void*)EVP_PKEY_CTX_set_rsa_padding,
        (void*)EVP_PKEY_CTX_set_signature_md,
        (void*)EVP_PKEY_derive,
        (void*)EVP_PKEY_derive_init,
        (void*)EVP_PKEY_derive_set_peer,
        (void*)EVP_PKEY_encrypt,
        (void*)EVP_PKEY_encrypt_init,
        (void*)EVP_PKEY_eq,
        (void*)EVP_PKEY_free,
        (void*)EVP_PKEY_fromdata,
        (void*)EVP_PKEY_fromdata_init,
        (void*)EVP_PKEY_generate,
        (void*)EVP_PKEY_get1_encoded_public_key,
        (void*)EVP_PKEY_get_base_id,
        (void*)EVP_PKEY_get_bits,
        (void*)EVP_PKEY_get_bn_param,
        (void*)EVP_PKEY_get_group_name,
        (void*)EVP_PKEY_get_id,
        (void*)EVP_PKEY_get_octet_string_param,
        (void*)EVP_PKEY_get_size,
        (void*)EVP_PKEY_get_utf8_string_param,
        (void*)EVP_PKEY_keygen,
        (void*)EVP_PKEY_keygen_init,
        (void*)EVP_PKEY_new,
        (void*)EVP_PKEY_new_raw_public_key,
        (void*)EVP_PKEY_public_check,
        (void*)EVP_PKEY_sign,
        (void*)EVP_PKEY_sign_init,
        (void*)EVP_PKEY_verify,
        (void*)EVP_PKEY_verify_init,
        (void*)EVP_aes_256_ctr,
        (void*)EVP_aes_256_gcm,
        (void*)EVP_get_cipherbyname,
        (void*)EVP_get_digestbyname,
        (void*)EVP_sha1,
        (void*)EVP_sha256,
        (void*)EVP_sha384,
        (void*)EVP_sha512,
        (void*)HMAC,
        (void*)OBJ_nid2obj,
        (void*)OBJ_nid2sn,
        (void*)OBJ_sn2nid,
        (void*)OBJ_txt2obj,
        (void*)OPENSSL_sk_new_null,
        (void*)OPENSSL_sk_num,
        (void*)OPENSSL_sk_pop_free,
        (void*)OPENSSL_sk_push,
        (void*)OPENSSL_sk_value,
        (void*)OSSL_EC_curve_nid2name,
        (void*)OSSL_PARAM_BLD_free,
        (void*)OSSL_PARAM_BLD_new,
        (void*)OSSL_PARAM_BLD_push_BN,
        (void*)OSSL_PARAM_BLD_push_octet_string,
        (void*)OSSL_PARAM_BLD_push_uint,
        (void*)OSSL_PARAM_BLD_push_utf8_string,
        (void*)OSSL_PARAM_BLD_to_param,
        (void*)OSSL_PARAM_construct_BN,
        (void*)OSSL_PARAM_construct_end,
        (void*)OSSL_PARAM_construct_octet_string,
        (void*)OSSL_PARAM_construct_utf8_string,
        (void*)OSSL_PARAM_free,
        (void*)OSSL_PROVIDER_try_load,
        (void*)OSSL_STORE_INFO_free,
        (void*)OSSL_STORE_INFO_get1_CERT,
        (void*)OSSL_STORE_INFO_get1_PKEY,
        (void*)OSSL_STORE_close,
        (void*)OSSL_STORE_expect,
        (void*)OSSL_STORE_load,
        (void*)OSSL_STORE_open,
        (void*)PEM_read_PUBKEY,
        (void*)PEM_read_PrivateKey,
        (void*)PEM_read_X509,
        (void*)PEM_read_bio_PrivateKey,
        (void*)PEM_read_bio_X509,
        (void*)PEM_write,
        (void*)PEM_write_PUBKEY,
        (void*)PEM_write_PrivateKey,
        (void*)PEM_write_X509,
        (void*)PKCS5_PBKDF2_HMAC,
        (void*)PKCS7_ATTR_SIGN_it,
        (void*)PKCS7_SIGNER_INFO_free,
        (void*)PKCS7_SIGNER_INFO_new,
        (void*)PKCS7_SIGNER_INFO_set,
        (void*)PKCS7_add0_attrib_signing_time,
        (void*)PKCS7_add1_attrib_digest,
        (void*)PKCS7_add_attrib_content_type,
        (void*)PKCS7_add_attrib_smimecap,
        (void*)PKCS7_add_certificate,
        (void*)PKCS7_add_signed_attribute,
        (void*)PKCS7_add_signer,
        (void*)PKCS7_content_new,
        (void*)PKCS7_ctrl,
        (void*)PKCS7_dataFinal,
        (void*)PKCS7_dataInit,
        (void*)PKCS7_free,
        (void*)PKCS7_get_signer_info,
        (void*)PKCS7_new,
        (void*)PKCS7_set_content,
        (void*)PKCS7_set_type,
        (void*)PKCS7_sign,
        (void*)PKCS7_verify,
        (void*)SHA512,
        (void*)X509_ALGOR_free,
        (void*)X509_ALGOR_set0,
        (void*)X509_ATTRIBUTE_free,
        (void*)X509_NAME_free,
        (void*)X509_NAME_oneline,
        (void*)X509_NAME_set,
        (void*)X509_VERIFY_PARAM_set1_host,
        (void*)X509_VERIFY_PARAM_set1_ip,
        (void*)X509_VERIFY_PARAM_set_hostflags,
        (void*)X509_free,
        (void*)X509_get0_pubkey,
        (void*)X509_get0_serialNumber,
        (void*)X509_get_issuer_name,
        (void*)X509_get_pubkey,
        (void*)X509_get_signature_info,
        (void*)X509_get_subject_name,
        (void*)X509_gmtime_adj,
        (void*)d2i_ASN1_OCTET_STRING,
        (void*)d2i_ECDSA_SIG,
        (void*)d2i_ECPKParameters,
        (void*)d2i_PKCS7,
        (void*)d2i_PUBKEY,
        (void*)d2i_X509,
        (void*)i2d_ASN1_INTEGER,
        (void*)i2d_ECDSA_SIG,
        (void*)i2d_PKCS7,
        (void*)i2d_PKCS7_fp,
        (void*)i2d_PUBKEY,
        (void*)i2d_PublicKey,
        (void*)i2d_X509,
        (void*)i2d_X509_NAME,
        (void*)SSL_ctrl,
        (void*)SSL_CTX_ctrl,
        (void*)SSL_CTX_free,
        (void*)SSL_CTX_new,
        (void*)SSL_CTX_set_default_verify_paths,
        (void*)SSL_CTX_set_options,
        (void*)SSL_do_handshake,
        (void*)SSL_free,
        (void*)SSL_get_error,
        (void*)SSL_get_wbio,
        (void*)SSL_get0_param,
        (void*)SSL_get1_session,
        (void*)SSL_new,
        (void*)SSL_read,
        (void*)SSL_SESSION_free,
        (void*)SSL_set_bio,
        (void*)SSL_set_connect_state,
        (void*)SSL_set_session,
        (void*)SSL_set_verify,
        (void*)SSL_shutdown,
        (void*)SSL_write,
        (void*)TLS_client_method,
};
