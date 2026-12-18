// 打开浏览器控制台（F12）并运行以下代码测试AI性能

// 测试函数已经添加到页面中
// 在浏览器控制台中运行：
testAIPerformance()

// 或者使用这个简化版本直接在控制台运行
function testAIPerformance() {
    console.log('开始测试AI助手性能...');
    
    const testQuestions = [
        '玉米锈病用什么药？',
        '粘虫怎么防治？',
        '玉米枯萎病的症状是什么？',
        '如何预防玉米黑粉病？',
        '玉米霜霉病的危害有哪些？'
    ];
    
    let testCount = 0;
    let totalTime = 0;
    let startTime = Date.now();
    
    function sendNextQuestion() {
        if (testCount >= 100) {
            const endTime = Date.now();
            totalTime = (endTime - startTime) / 1000;
            console.log(`\n=== AI性能测试结果 ===`);
            console.log(`总问题数: 100`);
            console.log(`总耗时: ${totalTime.toFixed(2)}秒`);
            console.log(`平均响应时间: ${(totalTime / 100).toFixed(3)}秒/问题`);
            console.log(`性能: ${(100 / totalTime).toFixed(2)}问题/秒`);
            console.log(`======================`);
            return;
        }
        
        const question = testQuestions[testCount % testQuestions.length];
        console.log(`测试 ${testCount + 1}/100: ${question}`);
        
        const startQTime = Date.now();
        
        fetch('/chat-with-ai', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                message: question,
                context: {
                    history: [],
                    topic: null
                },
                language: 'zh'
            })
        })
        .then(response => response.json())
        .then(data => {
            const endQTime = Date.now();
            const responseTime = (endQTime - startQTime) / 1000;
            console.log(`  响应时间: ${responseTime.toFixed(3)}秒`);
            
            testCount++;
            setTimeout(sendNextQuestion, 100);
        })
        .catch(error => {
            console.error(`  错误: ${error.message}`);
            testCount++;
            setTimeout(sendNextQuestion, 100);
        });
    }
    
    sendNextQuestion();
}