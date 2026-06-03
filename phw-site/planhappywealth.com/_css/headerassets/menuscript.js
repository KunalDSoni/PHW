(function ($) {


    $.fn.menumaker = function (options) {
        var cssmenu = $(this),
            settings = $.extend({
                format: "dropdown",
                sticky: false
            }, options);
        return this.each(function () {



            $(this).on('click', ".ddmenu-button", function () {


                $(this).toggleClass('menu-opened');
                var mainmenu = $(this).parent().next('ul');
                if (mainmenu.hasClass('open')) {
                    mainmenu.slideToggle().removeClass('open');
                } else {
                    mainmenu.slideToggle().addClass('open');
                    if (settings.format === "dropdown") {
                        mainmenu.find('ul').show();
                    }
                }
            });


            //cssmenu.find('li ul').parent().addClass('has-sub');

            multiTg = function () {
                //  cssmenu.find(".has-sub").prepend('<span class="submenu-button"></span>');
                cssmenu.on('click', ".submenu-button", function () {


                    $(this).toggleClass('submenu-opened');
                    if ($(this).siblings('ul').hasClass('open')) {
                        $(this).siblings('ul').removeClass('open').slideToggle();
                    }
                    else {
                        $(this).siblings('ul').addClass('open').slideToggle();
                    }
                });
            };


            if (settings.format === 'multitoggle') multiTg();
            else cssmenu.addClass('dropdown');
            if (settings.sticky === true) cssmenu.css('position', 'fixed');
            resizeFix = function () {
                var mediasize = 991;
                if ($(window).width() > mediasize) {
                    cssmenu.find('ul').show();

                    $("#cssmenu ul ul ul").each(function () {
                        var link = $(this);
                        var offset = link.offset();
                        var menuleft = offset.left;
                        var leftspace = menuleft + link.outerWidth();

                        if (leftspace > $(window).width()) {
                            $(this).addClass('menuspecclass');
                        }
                    });

                }
                if ($(window).width() <= mediasize) {
                    //cssmenu.find('ul').hide().removeClass('open');

                    $("#cssmenu ul ul ul").each(function () {
                        $(this).removeClass('menuspecclass');
                    });
                }
            };
            resizeFix();
            return $(window).on('resize', resizeFix);
        });
    };
})(jQuery);

(function ($) {
    $(document).ready(function () {
        $("#cssmenu").menumaker({
            format: "multitoggle"
        });
    });
})(jQuery);