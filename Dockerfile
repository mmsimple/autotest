FROM swr.cn-southwest-2.myhuaweicloud.com/dev-ops/python-alpine:cicdct
ADD framework /workspace/framework
ADD run_tests.py /workspace/run_tests.py
ADD requirements.txt /workspace/requirements.txt
RUN pip install -r /workspace/requirements.txt && mkdir -p /workspace/tests

# commit 以 [build] 开头会自动构建

# docker buildx build --platform linux/amd64 \
# -t swr.cn-southwest-2.myhuaweicloud.com/dev-ops/autotest:python-alpine \
# --push .

#docker run -it --rm -v /Users/sklun/Work/MAS/Git/mas_autotest/tests:/workspace/tests \
#    swr.cn-southwest-2.myhuaweicloud.com/dev-ops/autotest:python-alpine python /workspace/run_tests.py aps_backen
