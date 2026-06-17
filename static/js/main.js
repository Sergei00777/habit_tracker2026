$(document).ready(function() {
    // Обработка чекбоксов привычек
    $('.habit-checkbox').change(function() {
        const checkbox = $(this);
        const habitId = checkbox.data('habit-id');
        const date = checkbox.data('date');

        $.ajax({
            url: '/api/habit/toggle',
            method: 'POST',
            contentType: 'application/json',
            data: JSON.stringify({
                habit_id: habitId,
                date: date
            }),
            success: function(response) {
                if (response.success) {
                    // Анимация при отметке
                    checkbox.closest('td').css('background-color', '#d4edda');
                    setTimeout(() => {
                        checkbox.closest('td').css('background-color', '');
                    }, 300);

                    // Обновляем статистику на странице
                    updateDailyProgress();
                }
            }
        });
    });
});

function updateDailyProgress() {
    // Подсчет выполненных привычек за сегодня
    const today = new Date().toISOString().split('T')[0];
    let total = 0;
    let completed = 0;

    $('.habit-checkbox').each(function() {
        const checkboxDate = $(this).data('date');
        if (checkboxDate === today) {
            total++;
            if ($(this).is(':checked')) completed++;
        }
    });

    const percentage = total > 0 ? (completed / total * 100).toFixed(0) : 0;

    // Обновляем график прогресса дня
    if (typeof Plotly !== 'undefined') {
        const chartData = [{
            values: [completed, total - completed],
            labels: ['Выполнено', 'Не выполнено'],
            type: 'pie',
            marker: {colors: ['#28a745', '#dc3545']},
            textinfo: 'label+percent'
        }];

        Plotly.newPlot('dayProgressChart', chartData, {height: 300, margin: {t: 0}});
    }
}

// Инициализация графиков при загрузке
$(document).ready(function() {
    updateDailyProgress();

    // График недельной динамики
    if (document.getElementById('weeklyProgressChart')) {
        const weeklyData = calculateWeeklyProgress();

        Plotly.newPlot('weeklyProgressChart', [{
            x: weeklyData.weeks,
            y: weeklyData.progress,
            type: 'bar',
            marker: {color: '#17a2b8'},
            text: weeklyData.progress.map(p => p + '%'),
            textposition: 'auto'
        }], {
            title: 'Прогресс по неделям',
            xaxis: {title: 'Неделя'},
            yaxis: {title: 'Выполнение (%)', range: [0, 100]},
            height: 300
        });
    }
});

function calculateWeeklyProgress() {
    // Собираем данные по неделям
    const weeks = {};

    $('.habit-checkbox').each(function() {
        const dateStr = $(this).data('date');
        if (dateStr) {
            const date = new Date(dateStr);
            const weekNumber = getWeekNumber(date);

            if (!weeks[weekNumber]) {
                weeks[weekNumber] = {total: 0, completed: 0};
            }

            weeks[weekNumber].total++;
            if ($(this).is(':checked')) weeks[weekNumber].completed++;
        }
    });

    const weeksArray = Object.keys(weeks).sort();
    const progressArray = weeksArray.map(week => {
        const w = weeks[week];
        return w.total > 0 ? (w.completed / w.total * 100).toFixed(0) : 0;
    });

    return {
        weeks: weeksArray.map(w => `Неделя ${w}`),
        progress: progressArray
    };
}

function getWeekNumber(date) {
    const firstDayOfYear = new Date(date.getFullYear(), 0, 1);
    const pastDaysOfYear = (date - firstDayOfYear) / 86400000;
    return Math.ceil((pastDaysOfYear + firstDayOfYear.getDay() + 1) / 7);
}