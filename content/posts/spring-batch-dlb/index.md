---
title: "0038 Spring Batch – The Domain Language of Batch"
date: 2026-12-30
draft: false
slug: "spring-batch-dlb"
tags: ["Spring"]
categories: ["CS基础"]
summary: "Spring Batch – The Domain Language of Batch官方文档解读"
showToc: true
TocOpen: false
---

假设每天凌晨，银行需要执行一个批量任务：

1. 从文件中读取当天的交易数据。
2. 校验交易数据。
3. 计算交易结果。
4. 将结果写入 Oracle 数据库。
5. 如果执行失败，第二天可以从上次失败的位置继续执行。

这就是一个典型的 Spring Batch 应用场景。

## **一、先理解 Spring Batch 的整体架构**

Spring Batch 把一个批处理任务拆分成多个不同职责的组件。

![image.png](images/01-image.png)

[Spring Batch Overview. Spring batch is a framework that allows… | by Ankitha Gowda | Medium](https://images.openai.com/static-rsc-4/xJZwmI0Xp1p61tTCSJb3hmUXtRnsN_Eo3TeJJf1NjwUQ-ASTDCRcTGP1jbTI554QYeNe_LA4tElMVSLbsjR6Dthg1OPBvvTliG6d16v43aWfe9uvvVMiYMybMsRWRqS6EdKYtnfpl1-3_wfziH7CZeqGD_4IMHiyrTlQfJB_a28?purpose=inline)

[medium.com](https://medium.com/%40ankithahjpgowda/spring-batch-overview-ae780f6855d2?utm_source=chatgpt.com)

最重要的几个组件：

| 组件 | 大白话解释 |
| --- | --- |
| Job | 一个完整的批处理任务 |
| Step | Job 里面的一个执行步骤 |
| ItemReader | 负责读取数据 |
| ItemProcessor | 负责处理、校验、转换数据 |
| ItemWriter | 负责写出处理后的数据 |
| JobRepository | 负责保存任务执行记录和状态 |
| JobOperator | 负责启动、停止、重启任务 |

它们之间的关系：

- 一个 Job 可以包含一个或多个 Step。
- 一个 Step 有一个 ItemReader。
- 一个 Step 有一个 ItemWriter。
- ItemProcessor 是可选的。
- JobRepository 负责保存整个任务的执行信息。
- JobOperator 负责管理任务的启动、停止和重启。

**你可以把它理解为一条生产流水线：Job 是整个工厂，Step 是每道工序，Reader 是原材料入口，Processor 是加工环节，Writer 是成品出口。**

## **二、Job：一个完整的批处理任务**

`Job` 是 Spring Batch 最顶层的概念。

简单说：**Job 就是你要完成的一件完整的批量业务。**

例如银行每天的日终处理，可以定义为一个 Job：

```java
@Bean
public Job endOfDayJob(JobRepository jobRepository) {
    return new JobBuilder("endOfDayJob", jobRepository)
            .start(readTransactionStep())
            .next(calculateStep())
            .next(writeResultStep())
            .build();
}
```

这个 Job 包含三个 Step：

1. 读取交易数据。
2. 计算交易结果。
3. 将结果写入数据库。

Job 主要负责：

- 给任务起名字。
- 定义包含哪些 Step。
- 定义 Step 的执行顺序。
- 决定任务是否允许重新启动（Restartable）。

注意：Job 只负责组织整个任务，并不直接承担具体的数据读取、计算和写入工作。

### **2.1 JobInstance：一次业务任务的逻辑身份**

这是 Spring Batch 最容易让人混淆的概念之一。

先看一个例子：

银行每天晚上执行一次日终任务，任务名称叫 `EndOfDayJob`。

| 日期 | 业务任务 |
| --- | --- |
| 1月1日 | 处理1月1日的交易 |
| 1月2日 | 处理1月2日的交易 |
| 1月3日 | 处理1月3日的交易 |

虽然每天执行的都是同一个 Job，但它们实际上是不同的业务批次。

Spring Batch 用 `JobInstance` 来区分这些不同的业务批次。

例如：

- 1月1日的日终任务：JobInstance A。
- 1月2日的日终任务：JobInstance B。
- 1月3日的日终任务：JobInstance C。

**重点：JobInstance 表示的是某一次业务批次，而不是某一次实际运行。**

假设1月1日的任务执行失败了，第二天重新运行1月1日的任务：

它仍然属于1月1日的 JobInstance A，并不会因为重新执行就变成一个新的业务批次。

这里有一个重要意义：

- 使用原来的 JobInstance：意味着可以尝试从之前保存的状态继续执行。
- 使用新的 JobInstance：意味着开启一个新的业务批次，通常从头开始。

另外，JobInstance 本身并不决定究竟读取哪些数据。它只是负责区分批次。具体读取哪些数据，还是由 ItemReader 和业务逻辑决定。

### **2.2 JobParameters：用什么来区分不同的 JobInstance？**

那么问题来了：

Spring Batch 怎么知道1月1日和1月2日是两个不同的 JobInstance？

答案是：`JobParameters`。

它就是启动 Job 时传入的一组参数。

例如：

```java
JobParameters parameters = new JobParametersBuilder()
        .addLocalDate("scheduleDate", LocalDate.of(2026, 12, 27))
        .toJobParameters();
```

启动任务时传入业务日期。

那么：

```
Job名称：EndOfDayJob

参数：scheduleDate=2026-12-27
```

就可以确定一个 JobInstance。

而第二天：

```
Job名称：EndOfDayJob

参数：scheduleDate=2026-12-28
```

就对应另一个 JobInstance。

官方给出的核心关系是：

## **JobInstance 的组成**

**Job**

任务定义，例如 EndOfDayJob

**Identifying JobParameters**

用于区分任务实例的参数，例如业务日期

**JobInstance**

唯一的逻辑业务批次

这里还有一个细节：

并不是所有 JobParameters 都必须参与 JobInstance 的身份识别。

默认情况下，参数会参与识别，但 Spring Batch 也允许设置某些参数不参与识别。

例如：

- `businessDate`：参与识别。
- `operatorName`：不参与识别。
- `description`：不参与识别。

这样，即使操作人不同，只要业务日期和 Job 定义相同，也可以对应同一个 JobInstance。

### **2.3 JobExecution：一次实际执行过程**

这是另一个非常重要的概念。

`JobExecution` 表示：**某一个 JobInstance 实际被执行了一次。**

继续使用1月1日的例子。

假设：

- 1月1日晚上9点，任务开始执行。
- 晚上9点30分，数据库发生异常，任务失败。
- 1月2日晚上9点，重新执行1月1日的任务。
- 晚上9点30分，执行成功。

那么：

**同一个 JobInstance，产生两次 JobExecution**

**JobInstance A：1月1日日终任务**

同一个实例

**JobExecution 1**

第一次执行：1月1日 21:00

FAILED

21:30 执行失败

重新启动

**JobExecution 2**

第二次执行：1月2日 21:00

COMPLETED

21:30 执行成功

请特别记住：

| 概念 | 表示什么 | 是否会因重试而变化 |
| --- | --- | --- |
| Job | 任务定义 | 不变 |
| JobInstance | 业务批次身份 | 不变 |
| JobExecution | 实际执行的一次尝试 | 每次执行都会产生新的记录 |

一个 JobInstance 可以有多次 JobExecution，但同一个 JobInstance 在同一时间不能同时执行。

如果试图启动一个正在运行的 JobInstance，就会抛出 `JobExecutionAlreadyRunningException`。

不同 JobInstance 则可以并行运行。是否允许并行、是否会争抢相同业务数据，需要由调度和业务设计来控制。

#### **JobExecution 里面记录了什么？**

Spring Batch 会记录每次执行的详细情况：

| 属性 | 大白话解释 |
| --- | --- |
| Status | 当前执行状态：STARTED、FAILED、COMPLETED 等 |
| startTime | 开始执行的时间 |
| endTime | 结束执行的时间 |
| exitStatus | 执行结果和返回给调用方的退出码 |
| createTime | 这条执行记录创建的时间 |
| lastUpdated | 最近一次更新记录的时间 |
| executionContext | 保存执行过程中需要保留的数据 |
| failureExceptions | 执行过程中发生的异常 |

这些信息会持久化到数据库的 Batch 元数据表中。

所以 Spring Batch 不只是帮你执行任务，它还会记录任务到底执行得怎么样。

## **三、Step：Job 里面的一道工序**

一个 Job 可以由多个 Step 组成。

`Step` 就是一个独立的处理阶段。

例如，银行日终任务可以拆成：

| Step | 工作内容 |
| --- | --- |
| Step 1 | 从交易文件读取数据 |
| Step 2 | 校验交易数据 |
| Step 3 | 计算账户余额 |
| Step 4 | 将结果写入 Oracle |
| Step 5 | 生成日终报表 |

每个 Step 只关注自己的工作。

这样做的好处是：

- 每个步骤职责清晰。
- 可以单独配置每个步骤。
- 某个步骤失败，可以结合 Spring Batch 的状态管理机制进行恢复。
- 可以针对不同步骤设置不同的事务和处理策略。

### **3.1 StepExecution：某个 Step 的一次执行记录**

它和 JobExecution 的关系非常类似。

JobExecution 记录整个 Job 的执行情况。

StepExecution 记录某一个 Step 的执行情况。

例如：

```
JobInstance：2026-12-27 日终任务

JobExecution：第一次执行
    |
    |-- StepExecution：读取交易文件（成功）
    |
    |-- StepExecution：交易计算（成功）
    |
    |-- StepExecution：写入数据库（失败）
```

当 Job 重新执行时，会产生新的 JobExecution。

实际重新执行的 Step，也会产生新的 StepExecution。

注意：如果前面的 Step 失败，后面的 Step 根本没有启动，那么后面的 Step 不会产生 StepExecution 记录。

#### **StepExecution 会记录哪些信息？**

| 属性 | 大白话解释 |
| --- | --- |
| Status | Step 执行状态 |
| startTime | Step 开始时间 |
| endTime | Step 结束时间 |
| exitStatus | Step 执行结果 |
| executionContext | Step 自己需要保存的状态数据 |
| readCount | 成功读取了多少条数据 |
| writeCount | 成功写出了多少条数据 |
| commitCount | 成功提交了多少次事务 |
| rollbackCount | 发生了多少次事务回滚 |
| readSkipCount | 读取阶段跳过了多少条数据 |
| processSkipCount | 处理阶段跳过了多少条数据 |
| filterCount | Processor 过滤掉了多少条数据 |
| writeSkipCount | 写入阶段跳过了多少条数据 |

这些统计数据在排查生产问题时非常有价值。

例如：

```protobuf
readCount         = 10000
writeCount        = 9800
filterCount       = 100
processSkipCount  = 50
writeSkipCount    = 50
```

就可以初步判断：读取了1万条数据，最终写入9800条，另外100条被过滤，100条被跳过。

当然，实际排查时还需要结合异常日志和事务情况，不能仅凭计数判断全部原因。

## **四、ExecutionContext：任务断点续跑的关键**

这是整篇文档中非常重要的内容。

`ExecutionContext` 可以理解为：

**Spring Batch 提供的一个可以持久化到数据库的状态存储空间。**

为什么需要它？

假设：

银行有一个文件，里面有100万条交易记录。

Spring Batch 正在读取文件：

```
已经处理：
第1行
第2行
第3行
...
第40321行
```

突然服务器宕机了。

如果没有保存处理进度，重新执行时可能又要从第1行开始。

这不仅浪费时间，还可能造成重复处理。

Spring Batch 通过 ExecutionContext 解决这个问题。

### **4.1 它是如何工作的？**

假设 ItemReader 每读取一条记录，就维护当前读取位置。

在事务提交时，将当前读取位置保存到 ExecutionContext。

例如：

```java
executionContext.putLong(
    "linesReadCount",
    reader.getPosition()
);
```

这相当于告诉 Spring Batch：

```
我已经读取到第40321行了。
请把这个位置保存下来。
```

假设之后任务失败。

下次重新启动时：

1. Spring Batch 从数据库中恢复之前保存的 ExecutionContext。
2. ItemReader 读取之前保存的位置。
3. 找到上次处理的位置。
4. 从后续位置继续读取。

这样就实现了断点续跑。

**断点续跑示意**

第一次执行

失败

已处理 40,321 / 100,000 条（示意）

ExecutionContext 保存读取位置

第二次执行

继续执行

从已保存的位置恢复，最终处理完成

### **4.2 ExecutionContext 有两种**

这是一个非常容易忽略的细节。

Spring Batch 有两种不同作用范围的 ExecutionContext：

| 类型 | 作用范围 | 保存时机 |
| --- | --- | --- |
| JobExecutionContext | 整个 Job | 通常在 Step 执行之间保存 |
| StepExecutionContext | 单个 Step | 在 Step 的事务提交点保存 |

举个例子：

假设 Job 包含三个 Step：

```
Job
 |
 |-- Step 1：读取文件
 |
 |-- Step 2：计算数据
 |
 |-- Step 3：写入数据库
```

JobExecutionContext 可以保存整个 Job 都需要使用的信息，例如：

```
业务日期：2026-12-27
总处理记录数：100000
```

StepExecutionContext 可以保存当前 Step 的执行进度，例如：

```
当前读取文件位置：40321
当前处理批次：8
```

两者不是同一个对象，互相独立。

### **4.3 ExecutionContext 使用时需要注意什么？**

官方特别强调两个问题：

**第一，保存的数据必须能够序列化。**

因为 Spring Batch 需要把这些数据保存到数据库，后续还要恢复出来。

因此，放进去的数据需要实现 `Serializable`，或者使用适当的自定义序列化机制。

**第二，注意 Key 冲突。**

ExecutionContext 本质上是一个 Key-Value 集合。

例如：

```java
executionContext.put("count", 100);
```

如果其他代码也使用了 `count` 这个 Key，就可能覆盖原来的值。

建议使用有业务含义的 Key：

```java
executionContext.put("transactionReader.readCount", 100);
```

### **4.4 一个非常重要的生产注意事项**

断点续跑不代表业务数据天然不会重复。

例如：

- 数据已经写入 Oracle。
- 事务提交成功。
- 但是程序在保存或更新其他状态时发生异常。

如果重启时恢复位置不正确，或者 Reader 不支持状态恢复，就可能重复处理数据。

因此，真正的生产级批处理还需要考虑：

- Reader 是否支持状态保存和恢复。
- 事务提交点与读取进度是否一致。
- Writer 是否具有幂等性。
- 是否存在重复写入风险。
- 业务数据是否有唯一键约束。

**ExecutionContext 解决的是执行状态恢复问题，不是自动保证业务数据 exactly-once。**

## **五、JobRepository：Spring Batch 的任务档案库**

`JobRepository` 是 Spring Batch 用来保存任务元数据的地方。

你可以把它理解成一个专门管理批处理任务的数据库档案系统。

它主要保存：

- JobInstance：有哪些业务批次。
- JobExecution：每个批次执行了几次、执行结果如何。
- StepExecution：每个步骤执行的情况。
- ExecutionContext：任务执行过程中需要保存的状态。
- JobParameters：启动任务时使用的参数。

例如，Spring Batch 会通过这些元数据表保存信息：

| 表名 | 用途 |
| --- | --- |
| BATCH_JOB_INSTANCE | 保存 JobInstance |
| BATCH_JOB_EXECUTION | 保存 JobExecution |
| BATCH_JOB_EXECUTION_PARAMS | 保存启动参数 |
| BATCH_STEP_EXECUTION | 保存 StepExecution |
| BATCH_JOB_EXECUTION_CONTEXT | 保存 Job 级别的执行上下文 |
| BATCH_STEP_EXECUTION_CONTEXT | 保存 Step 级别的执行上下文 |

这些表不是用来存储银行的交易业务数据的，而是用来管理 Spring Batch 自身的执行过程。

例如：

```
业务数据库：
    交易流水表
    账户余额表
    日终结果表

Spring Batch 元数据库：
    Job 执行记录
    Step 执行记录
    执行状态
    断点信息
```

两者职责不同。

Spring Batch 启动任务时，会从 JobRepository 获取执行记录；执行过程中，也会不断把 JobExecution 和 StepExecution 等信息保存进去。

在 Java 配置中，通常由 Spring Batch 自动配置 JobRepository。

## **六、JobOperator：任务管理操作员**

`JobOperator` 是用来管理 Job 运行的接口。

简单理解：Job 是任务本身，而 JobOperator 是管理任务的人。

它提供了以下操作：

| 方法 | 大白话解释 |
| --- | --- |
| start() | 启动一个 Job |
| startNextInstance() | 启动该 Job 的下一个实例 |
| stop() | 停止正在执行的任务 |
| restart() | 重新启动之前失败的任务 |
| abandon() | 将执行标记为放弃，不再作为可恢复任务处理 |

例如：

```java
public interface JobOperator {

    JobExecution start(
        Job job,
        JobParameters jobParameters
    ) throws Exception;

    JobExecution startNextInstance(
        Job job
    ) throws Exception;

    boolean stop(
        JobExecution jobExecution
    ) throws Exception;

    JobExecution restart(
        JobExecution jobExecution
    ) throws Exception;

    JobExecution abandon(
        JobExecution jobExecution
    ) throws Exception;
}
```

这里需要理解一个区别：

- JobOperator：负责管理任务。
- JobLauncher：负责启动和执行 Job。
- JobRepository：负责保存执行元数据。

它们各司其职。

实际项目中，通常还会结合 Spring Scheduler、Quartz 或外部调度平台来决定什么时候启动任务。

## **七、ItemReader：数据读取器**

`ItemReader` 的职责非常简单：

**每次读取一条数据，交给后续处理环节。**

例如：

银行有一个交易文件：

```
交易流水1
交易流水2
交易流水3
交易流水4
...
```

ItemReader 每次读取一条：

```java
public interface ItemReader<T> {

    T read() throws Exception;
}
```

当没有更多数据可以读取时，返回 `null`。

常见的数据来源：

- CSV 文件。
- 普通文本文件。
- 数据库。
- JDBC ResultSet。
- JMS 消息。
- 其他自定义数据源。

例如：

```
ItemReader
    |
    |-- 读取第1条交易
    |
    |-- 读取第2条交易
    |
    |-- 读取第3条交易
    |
    |-- 没有更多数据，返回 null
```

Reader 只负责读取数据，不应该承担复杂的业务计算。

## **八、ItemProcessor：数据处理器**

`ItemProcessor` 负责对读取的数据进行加工。

例如，读取到一条银行交易记录：

```json
{
  "account": "10001",
  "amount": 1000
}
```

Processor 可以做：

1. 校验交易金额是否合法。
2. 检查账户是否有效。
3. 计算手续费。
4. 转换数据格式。
5. 过滤不符合条件的数据。

它的核心接口：

```java
public interface ItemProcessor<I, O> {

    O process(I item) throws Exception;
}
```

这里的 I 是输入类型，O 是输出类型。

例如：

```java
public class TransactionProcessor
        implements ItemProcessor<Transaction, TransactionResult> {

    @Override
    public TransactionResult process(Transaction transaction) {

        if (transaction.getAmount() <= 0) {
            return null;
        }

        TransactionResult result = new TransactionResult();

        result.setAccount(transaction.getAccount());
        result.setAmount(transaction.getAmount());

        return result;
    }
}
```

这里有一个重要规则：

**如果 Processor 返回 null，Spring Batch 就会把这条数据过滤掉，不再交给 Writer 写入。**

注意，过滤和跳过（Skip）是两回事：

- Filter：业务逻辑主动决定不要这条数据。
- Skip：读取、处理或写入时发生了符合跳过策略的异常，框架根据配置允许忽略这条数据。

## **九、ItemWriter：数据写入器**

`ItemWriter` 负责把处理完成的数据写出去。

例如：

```
ItemReader
    |
    |-- 读取100条交易
    |
ItemProcessor
    |
    |-- 校验、计算、转换
    |
ItemWriter
    |
    |-- 将100条结果写入Oracle
```

它的接口：

```java
public interface ItemWriter<T> {

    void write(Chunk<? extends T> chunk) throws Exception;
}
```

这里有个重要区别：

Reader 是一次读取一条数据，而 Writer 通常是一次接收一批数据（Chunk）。

例如：

```
Reader：读取1条
Reader：读取1条
Reader：读取1条
...
累计100条

Processor：逐条处理

Writer：一次写入100条
```

这样可以减少数据库交互次数，提高批量处理效率。

当然，具体每批处理多少条，由 Step 的 Chunk 配置决定。

## **十、Batch Namespace：XML 配置方式**

Spring Batch 提供了 XML Namespace，让开发者可以通过 XML 配置 Job 和 Step。

例如：

```xml
<job id="ioSampleJob">
    <step id="step1">
        <tasklet>
            <chunk
                reader="itemReader"
                writer="itemWriter"
                commit-interval="100"/>
        </tasklet>
    </step>
</job>
```

这段配置表达的意思是：

1. 创建一个 Job，叫 `ioSampleJob`。
2. Job 中包含一个 Step，叫 `step1`。
3. 这个 Step 使用 Tasklet 执行。
4. 使用 `itemReader` 读取数据。
5. 使用 `itemWriter` 写入数据。
6. 每处理100条数据，提交一次事务。

这里的 `commit-interval` 可以理解为每个 Chunk 的提交数量。

**版本注意：原文对应 Spring Batch 6.1.1。官方已经在 Spring Batch 6.0 将 XML Namespace 标记为弃用，并计划在 Spring Batch 7.0 移除。新项目建议优先使用 Java Configuration。**

Home

# **十一、整篇文档最重要的知识点总结**

如果你只记住这张表，就基本掌握了本文的核心内容。

| 核心概念 | 一句话理解 |
| --- | --- |
| Job | 一个完整的批处理任务 |
| Step | Job 中的一个独立执行步骤 |
| JobInstance | 一次逻辑上的业务批次 |
| JobParameters | 用来区分 JobInstance 的启动参数 |
| JobExecution | Job 的一次实际执行记录 |
| StepExecution | Step 的一次实际执行记录 |
| ExecutionContext | 保存执行状态，实现断点恢复 |
| JobRepository | 保存所有任务执行元数据 |
| JobOperator | 管理任务的启动、停止和重启 |
| ItemReader | 读取数据 |
| ItemProcessor | 处理、转换、过滤数据 |
| ItemWriter | 批量写出数据 |

## **十二、用一张图串联所有概念**

## **Spring Batch 完整执行模型**

**Job**

完整批处理任务

**JobInstance**

由 Job + Identifying JobParameters 确定

**JobExecution**

每次实际运行都会产生一次执行记录

**StepExecution**

**ItemReader**

读取数据

**ItemProcessor**

处理、转换、过滤（可选）

**ItemWriter**

批量写出数据

**JobRepository**

持久化 Job、Step、执行状态和上下文

**ExecutionContext**

保存状态，支持失败后的恢复

**JobOperator**

启动、停止、重启、管理任务

## **十三、结合实际生产开发，我建议重点理解这5个问题**

对于有 Spring Boot、Oracle 和银行批处理开发经验的开发者，真正值得深入研究的不是记住这些类名，而是理解它们在生产环境中的作用。

1. **JobInstance 和 JobExecution 的区别**：为什么同一个业务日期重跑，不能随便生成新的 JobInstance？错误使用会带来什么问题？

2. **ExecutionContext 的持久化机制**：Chunk 提交时，读取位置如何保存？程序宕机后如何恢复？事务回滚时状态如何处理？

3. **JobRepository 的数据库机制**：元数据表之间有什么关系？并发启动时如何避免重复执行？数据库事务如何参与？

4. **Step 的 Chunk 事务机制**：Reader、Processor、Writer 如何协作？每100条提交一次意味着什么？出现异常时哪些操作会回滚？

5. **重跑和幂等性**：Spring Batch 能够恢复执行状态，但如何避免业务数据重复写入？如何设计可安全重跑的银行批处理任务？
