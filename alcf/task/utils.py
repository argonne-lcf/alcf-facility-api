from alcf.filesystem.alcf_adapter import AlcfAdapter as FilesystemAdaptor
from app.routers.filesystem import models as filesystem_models

# Instantiate the Filesystem adaptor
filesystem_adaptor = FilesystemAdaptor()

# Maping between filesystem commands and the adaptor functions
filesystem_commands = {
    "ls": filesystem_adaptor.ls,
    "chmod": filesystem_adaptor.chmod,
    "chown": filesystem_adaptor.chown,
    "head": filesystem_adaptor.head,
    "view": filesystem_adaptor.view,
    "mkdir": filesystem_adaptor.mkdir,
    "rm": filesystem_adaptor.rm,
    "checksum": filesystem_adaptor.checksum,
    "file": filesystem_adaptor.file,
    "tail": filesystem_adaptor.tail,
    "cp": filesystem_adaptor.cp,
    "mv": filesystem_adaptor.mv,
    "stat": filesystem_adaptor.stat,
}

# Mapping between filesystem commands and result formating functions (needed for newly generate result)
filesystem_format_functions = {
    "ls": filesystem_adaptor.format_ls_response,
    "chmod": filesystem_adaptor.format_chmod_response,
    "chown": filesystem_adaptor.format_chown_response,
    "head": filesystem_adaptor.format_head_response,
    "view": filesystem_adaptor.format_view_response,
    "mkdir": filesystem_adaptor.format_mkdir_response,
    "rm": filesystem_adaptor.format_rm_response,
    "checksum": filesystem_adaptor.format_checksum_response,
    "file": filesystem_adaptor.format_file_response,
    "tail": filesystem_adaptor.format_tail_response,
    "cp": filesystem_adaptor.format_cp_response,
    "mv": filesystem_adaptor.format_mv_response,
    "stat": filesystem_adaptor.format_stat_response,
}

# Mapping between filesystem commands and response type (needed for database extraction)
filesystem_model_responses = {
    "ls": filesystem_models.GetDirectoryLsResponse,
    "chmod": filesystem_models.PutFileChmodResponse,
    "chown": filesystem_models.PutFileChownResponse,
    "view": filesystem_models.GetViewFileResponse,
    "mkdir": filesystem_models.PostMkdirResponse,
    "checksum": filesystem_models.GetFileChecksumResponse,
    "file": filesystem_models.GetFileTypeResponse,
    "tail": filesystem_models.GetFileTailResponse,
    "copy": filesystem_models.PostCopyResponse,
    "mv": filesystem_models.PostMoveResponse,
    "stat": filesystem_models.GetFileStatResponse
}