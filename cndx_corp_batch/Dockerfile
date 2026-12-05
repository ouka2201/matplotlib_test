# ================================
# Base image
# ================================
FROM python:3.12-slim

# ================================
# OS packages
# ================================
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    curl \
    wget \
    tzdata \
    && rm -rf /var/lib/apt/lists/*

# ================================
# Environment
# ================================
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# ================================
# Workdir（プロジェクトルート）
# ================================
WORKDIR /app/cndx_corp_batch

# ================================
# Java
# ================================
# ENV JAVA_VERSION=11.0.20
# ENV JAVA_HOME=/opt/jdk
# ENV PATH="$JAVA_HOME/bin:$PATH"

# RUN wget https://github.com/adoptium/temurin11-binaries/releases/download/jdk-11.0.20+8/OpenJDK11U-jdk_x64_linux_hotspot_${JAVA_VERSION}_8.tar.gz -P /tmp \
#     && tar -xzf /tmp/OpenJDK11U-jdk_x64_linux_hotspot_${JAVA_VERSION}_8.tar.gz -C /opt \
#     && ln -s /opt/jdk-${JAVA_VERSION}+8 ${JAVA_HOME} \
#     && rm /tmp/OpenJDK11U-jdk_x64_linux_hotspot_${JAVA_VERSION}_8.tar.gz

# ================================
# Hadoop
# ================================
# ENV HADOOP_VERSION=3.3.5
# ENV HADOOP_HOME=/opt/hadoop
# ENV PATH=$HADOOP_HOME/bin:$HADOOP_HOME/sbin:$PATH

# RUN wget https://downloads.apache.org/hadoop/common/hadoop-${HADOOP_VERSION}/hadoop-${HADOOP_VERSION}.tar.gz \
#     && tar -xzf hadoop-${HADOOP_VERSION}.tar.gz -C /opt \
#     && ln -s /opt/hadoop-${HADOOP_VERSION} ${HADOOP_HOME} \
#     && rm hadoop-${HADOOP_VERSION}.tar.gz

# ENV CLASSPATH=$CLASSPATH:/opt/bdfs/bluedata-dtap.jar
# ENV HADOOP_CLASSPATH=$HADOOP_CLASSPATH:/opt/bdfs/bluedata-dtap.jar

# ================================
# Python deps（キャッシュ効かせる）
# ================================
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN python -m playwright install --with-deps chromium

# ================================
# Hadoop config
# ================================
# COPY core-site.xml /opt/hadoop/etc/hadoop/core-site.xml

# ================================
# Application code
# cndx_corp_batch 配下を丸ごと COPY
# ================================
COPY . .

# ENV PYTHONPATH=/app

# ================================
# EntryPoint
# ================================
ENTRYPOINT ["python", "-m", "entrypoints.electric_vis"]
