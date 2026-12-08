	.section .rodata
	.balign 16
	.global mkds_payload_start
	.global mkds_payload_end
mkds_payload_start:
	.incbin "../../build/image_318125m_probe/payload.bin"
mkds_payload_end:
	.section .note.GNU-stack,"",@progbits
